import { Router } from "express";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import { z } from "zod";
import { env } from "../../config/env";
import { prisma } from "../../config/prisma";
import { ApiError, sendData, serialize } from "../../utils/api";
import { validate } from "../../middleware/validate";
import { loginLimiter } from "../../middleware/rate-limit";
import {
  requireAuth,
  revokeTokens,
  signAccessToken,
  signRefreshToken,
  tokenVersionMatches,
  type RefreshTokenPayload,
} from "../../middleware/auth";

export const authRouter = Router();

const loginSchema = z.object({
  email: z.string().trim().email("Email không hợp lệ"),
  password: z.string().min(1, "Chưa nhập mật khẩu"),
});

authRouter.post("/login", loginLimiter, validate(loginSchema), async (req, res, next) => {
  try {
    const { email, password } = req.body as z.infer<typeof loginSchema>;

    const user = await prisma.user.findFirst({
      where: { email: email.toLowerCase(), deletedAt: null },
    });

    // Cùng một thông báo cho cả hai trường hợp sai email và sai mật khẩu,
    // để không tiết lộ email nào đang tồn tại trong hệ thống.
    const invalid = new ApiError(401, "INVALID_CREDENTIALS", "Email hoặc mật khẩu không đúng");

    if (!user) {
      // Vẫn băm một lần để thời gian phản hồi không khác biệt rõ rệt.
      await bcrypt.compare(password, "$2a$10$invalidinvalidinvalidinvalidinvalidinvalidin");
      throw invalid;
    }
    // So mật khẩu TRƯỚC khi báo khóa: người không biết mật khẩu luôn nhận cùng
    // một câu lỗi, không dò được email nào có tài khoản (kể cả đã bị khóa).
    const matched = await bcrypt.compare(password, user.passwordHash);
    if (!matched) throw invalid;
    if (!user.isActive) throw ApiError.forbidden("Tài khoản đã bị khóa");

    await prisma.user.update({
      where: { id: user.id },
      data: { lastLoginAt: new Date() },
    });

    sendData(res, {
      accessToken: signAccessToken(user),
      refreshToken: signRefreshToken(user),
      user: {
        id: user.id,
        email: user.email,
        fullName: user.fullName,
        role: user.role,
        avatarUrl: user.avatarUrl,
      },
    });
  } catch (error) {
    next(error);
  }
});

const refreshSchema = z.object({ refreshToken: z.string().min(1) });

authRouter.post("/refresh", validate(refreshSchema), async (req, res, next) => {
  try {
    const { refreshToken } = req.body as z.infer<typeof refreshSchema>;

    let payload: RefreshTokenPayload;
    try {
      payload = jwt.verify(refreshToken, env.JWT_REFRESH_SECRET) as RefreshTokenPayload;
    } catch {
      throw ApiError.unauthorized("Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại");
    }

    const user = await prisma.user.findFirst({
      where: { id: payload.sub, isActive: true, deletedAt: null },
    });
    if (!user) throw ApiError.unauthorized("Tài khoản không còn hiệu lực");
    if (!tokenVersionMatches(payload, user)) {
      throw ApiError.unauthorized("Phiên đăng nhập đã kết thúc, vui lòng đăng nhập lại");
    }

    sendData(res, {
      accessToken: signAccessToken(user),
      refreshToken: signRefreshToken(user),
    });
  } catch (error) {
    next(error);
  }
});

const logoutSchema = z.object({ refreshToken: z.string().min(1).optional() });

/**
 * Đăng xuất: thu hồi mọi token của tài khoản (tăng token_version), nên refresh
 * token cũ không đổi được token mới nữa. Nhận refresh token thay vì access
 * token vì access token có thể đã hết hạn lúc người dùng bấm đăng xuất.
 * Token sai hoặc thiếu vẫn trả thành công — phía web đằng nào cũng xóa token.
 *
 * Đánh đổi: đăng xuất ở một máy là đăng xuất mọi máy của tài khoản đó.
 */
authRouter.post("/logout", validate(logoutSchema), async (req, res, next) => {
  try {
    const { refreshToken } = req.body as z.infer<typeof logoutSchema>;
    if (refreshToken) {
      try {
        const payload = jwt.verify(refreshToken, env.JWT_REFRESH_SECRET) as RefreshTokenPayload;
        const user = await prisma.user.findUnique({ where: { id: payload.sub } });
        if (user && tokenVersionMatches(payload, user)) await revokeTokens(user.id);
      } catch {
        // Token hết hạn hoặc sai: không còn gì để thu hồi.
      }
    }
    sendData(res, { loggedOut: true });
  } catch (error) {
    next(error);
  }
});

authRouter.get("/me", requireAuth, async (req, res, next) => {
  try {
    const user = await prisma.user.findUnique({
      where: { id: req.user!.id },
      select: {
        id: true,
        email: true,
        fullName: true,
        role: true,
        avatarUrl: true,
        lastLoginAt: true,
      },
    });
    sendData(res, serialize(user));
  } catch (error) {
    next(error);
  }
});

const passwordSchema = z.object({
  currentPassword: z.string().min(1, "Chưa nhập mật khẩu hiện tại"),
  newPassword: z
    .string()
    .min(10, "Mật khẩu mới phải dài ít nhất 10 ký tự")
    .max(128),
});

authRouter.patch(
  "/password",
  requireAuth,
  validate(passwordSchema),
  async (req, res, next) => {
    try {
      const { currentPassword, newPassword } = req.body as z.infer<typeof passwordSchema>;

      const user = await prisma.user.findUniqueOrThrow({ where: { id: req.user!.id } });
      const matched = await bcrypt.compare(currentPassword, user.passwordHash);
      if (!matched) throw ApiError.badRequest("Mật khẩu hiện tại không đúng");

      // Đổi mật khẩu thì đăng xuất mọi nơi khác; trả cặp token mới để phiên
      // đang dùng không bị đẩy ra.
      const updated = await prisma.user.update({
        where: { id: user.id },
        data: { passwordHash: await bcrypt.hash(newPassword, 12), tokenVersion: { increment: 1 } },
      });

      sendData(res, {
        changed: true,
        accessToken: signAccessToken(updated),
        refreshToken: signRefreshToken(updated),
      });
    } catch (error) {
      next(error);
    }
  },
);
