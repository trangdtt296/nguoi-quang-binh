import type { NextFunction, Request, Response } from "express";
import jwt from "jsonwebtoken";
import type { UserRole } from "@prisma/client";
import { env } from "../config/env";
import { prisma } from "../config/prisma";
import { ApiError } from "../utils/api";

export interface AuthUser {
  id: string;
  email: string;
  role: UserRole;
  fullName: string;
}

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Express {
    interface Request {
      user?: AuthUser;
    }
  }
}

export interface AccessTokenPayload {
  sub: string;
  role: UserRole;
  /** Phiên bản token của user lúc cấp; khác users.token_version là token đã bị thu hồi. */
  ver?: number;
}

export interface RefreshTokenPayload {
  sub: string;
  ver?: number;
}

type TokenOwner = { id: string; role: UserRole; tokenVersion: number };

export function signAccessToken(user: TokenOwner) {
  return jwt.sign({ sub: user.id, role: user.role, ver: user.tokenVersion }, env.JWT_ACCESS_SECRET, {
    expiresIn: env.JWT_ACCESS_EXPIRES,
  } as jwt.SignOptions);
}

export function signRefreshToken(user: Pick<TokenOwner, "id" | "tokenVersion">) {
  return jwt.sign({ sub: user.id, ver: user.tokenVersion }, env.JWT_REFRESH_SECRET, {
    expiresIn: env.JWT_REFRESH_EXPIRES,
  } as jwt.SignOptions);
}

/** Token cấp trước khi có cột token_version không mang "ver" — coi như phiên bản 0. */
export const tokenVersionMatches = (payload: { ver?: number }, user: { tokenVersion: number }) =>
  (payload.ver ?? 0) === user.tokenVersion;

/**
 * Thu hồi mọi token đang có của một user (đăng xuất, khóa, xóa, đổi mật khẩu).
 * Token không trạng thái nên không xóa được từng cái; tăng phiên bản là cách
 * làm tất cả mất hiệu lực cùng lúc mà không cần bảng lưu token.
 */
export function revokeTokens(userId: string) {
  return prisma.user.update({ where: { id: userId }, data: { tokenVersion: { increment: 1 } } });
}

/**
 * Bắt buộc đăng nhập.
 *
 * Mỗi request đều đọc lại user từ database thay vì tin hoàn toàn vào token:
 * nếu tài khoản bị khóa hoặc đổi vai trò, thay đổi có hiệu lực ngay, không
 * phải đợi token hết hạn.
 */
export async function requireAuth(req: Request, _res: Response, next: NextFunction) {
  try {
    const header = req.headers.authorization;
    if (!header?.startsWith("Bearer ")) throw ApiError.unauthorized();

    const token = header.slice(7);
    let payload: AccessTokenPayload;
    try {
      payload = jwt.verify(token, env.JWT_ACCESS_SECRET) as AccessTokenPayload;
    } catch {
      throw ApiError.unauthorized("Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại");
    }

    const user = await prisma.user.findFirst({
      where: { id: payload.sub, isActive: true, deletedAt: null },
      select: { id: true, email: true, role: true, fullName: true, tokenVersion: true },
    });

    if (!user) throw ApiError.unauthorized("Tài khoản không còn hiệu lực");
    if (!tokenVersionMatches(payload, user)) {
      throw ApiError.unauthorized("Phiên đăng nhập đã kết thúc, vui lòng đăng nhập lại");
    }

    const { tokenVersion: _version, ...authUser } = user;
    req.user = authUser;
    next();
  } catch (error) {
    next(error);
  }
}
