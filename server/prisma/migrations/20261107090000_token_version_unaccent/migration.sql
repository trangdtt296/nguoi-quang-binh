-- Thu hồi token: mỗi token mang số phiên bản; tăng số này là mọi token cũ mất hiệu lực.
ALTER TABLE "users" ADD COLUMN "token_version" INTEGER NOT NULL DEFAULT 0;

-- Tìm kiếm không dấu: unaccent('Sơn Đoòng') = 'Son Doong'.
CREATE EXTENSION IF NOT EXISTS unaccent;
