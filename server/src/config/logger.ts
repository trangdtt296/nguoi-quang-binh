import pino from "pino";
import { env } from "./env";

/**
 * Trường không bao giờ được ghi ra log: token đăng nhập, cookie, mật khẩu.
 * Log được gom lên dịch vụ ngoài (Render) và nhiều người đọc được; lộ access
 * hay refresh token ở đó là ai cũng đăng nhập thay người khác được.
 */
const REDACTED_PATHS = [
  "req.headers.authorization",
  "req.headers.cookie",
  'res.headers["set-cookie"]',
  // Phòng khi sau này có chỗ log cả body request.
  "req.body.password",
  "req.body.currentPassword",
  "req.body.newPassword",
  "req.body.refreshToken",
  "*.password",
  "*.refreshToken",
  "*.accessToken",
];

export const logger = pino({
  level: env.isProduction ? "info" : "debug",
  redact: { paths: REDACTED_PATHS, censor: "[đã ẩn]" },
  // Ở production ghi JSON một dòng cho dễ gom log; ở dev không cần.
  transport: env.isProduction
    ? undefined
    : { target: "pino/file", options: { destination: 1 } },
});
