import { Router } from "express";
import multer from "multer";
import { v2 as cloudinary } from "cloudinary";
import { env } from "../../config/env";
import { prisma } from "../../config/prisma";
import { searchOn } from "../../utils/public-filters";
import { ApiError, buildMeta, readPaging, sendData, serialize } from "../../utils/api";
import { requireAuth } from "../../middleware/auth";
import { requireAdmin } from "../../middleware/rbac";

export const mediaRouter = Router();

if (env.hasCloudinary) {
  cloudinary.config({
    cloud_name: env.CLOUDINARY_CLOUD_NAME,
    api_key: env.CLOUDINARY_API_KEY,
    api_secret: env.CLOUDINARY_API_SECRET,
    secure: true,
  });
}

const ALLOWED = ["image/jpeg", "image/png", "image/webp", "image/gif", "image/avif"];
const MAX_BYTES = 8 * 1024 * 1024;

/**
 * Giữ file trong bộ nhớ rồi đẩy thẳng lên Cloudinary, không ghi ra đĩa —
 * Render gói free không có ổ đĩa bền, file ghi ra sẽ mất khi service ngủ dậy.
 */
const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: MAX_BYTES, files: 1 },
  fileFilter: (_req, file, cb) => {
    if (!ALLOWED.includes(file.mimetype)) {
      cb(new Error("Chỉ nhận ảnh JPG, PNG, WebP, GIF hoặc AVIF"));
      return;
    }
    cb(null, true);
  },
});

mediaRouter.use(requireAuth);

mediaRouter.get("/", async (req, res, next) => {
  try {
    const { page, limit, skip } = readPaging(req.query, 24);
    const { q, type } = req.query as Record<string, string>;

    const where = {
      deletedAt: null,
      ...(type ? { type: type as never } : {}),
      ...((await searchOn("media", ["fileName", "altText"], q)) ?? {}),
    };

    const [items, total, usage] = await Promise.all([
      prisma.media.findMany({
        where,
        orderBy: { createdAt: "desc" },
        skip,
        take: limit,
        include: { uploadedBy: { select: { id: true, fullName: true } } },
      }),
      prisma.media.count({ where }),
      prisma.media.aggregate({ where: { deletedAt: null }, _sum: { sizeBytes: true } }),
    ]);

    sendData(
      res,
      serialize({ items, totalBytes: usage._sum.sizeBytes ?? 0n }),
      buildMeta(total, page, limit),
    );
  } catch (error) {
    next(error);
  }
});

mediaRouter.post("/upload", upload.single("file"), async (req, res, next) => {
  try {
    if (!env.hasCloudinary) {
      throw new ApiError(
        503,
        "UPLOAD_UNAVAILABLE",
        "Chưa cấu hình Cloudinary nên chưa tải ảnh lên được. Kiểm tra biến môi trường CLOUDINARY_*.",
      );
    }
    if (!req.file) throw ApiError.badRequest("Chưa chọn file để tải lên");

    const folder = (req.body.folder as string | undefined)?.trim() || "nguoi-quang-binh";

    const result = await new Promise<Record<string, unknown>>((resolve, reject) => {
      const stream = cloudinary.uploader.upload_stream(
        { folder, resource_type: "image" },
        (error, uploaded) => {
          if (error || !uploaded) reject(error ?? new Error("Tải ảnh lên thất bại"));
          else resolve(uploaded as unknown as Record<string, unknown>);
        },
      );
      stream.end(req.file!.buffer);
    });

    const media = await prisma.media.create({
      data: {
        publicId: result.public_id as string,
        url: result.secure_url as string,
        thumbnailUrl: cloudinary.url(result.public_id as string, {
          width: 400,
          height: 300,
          crop: "fill",
          fetch_format: "auto",
          quality: "auto",
        }),
        type: "image",
        fileName: req.file.originalname,
        mimeType: req.file.mimetype,
        sizeBytes: BigInt(req.file.size),
        width: result.width as number,
        height: result.height as number,
        altText: (req.body.altText as string | undefined)?.trim() || req.file.originalname,
        folder,
        uploadedById: req.user!.id,
      },
    });

    sendData(res, serialize(media), undefined, 201);
  } catch (error) {
    next(error);
  }
});

/* ---------- Ảnh đang được dùng ở đâu ---------- */

export interface MediaUsage {
  /** Loại nội dung, để web dựng liên kết tới trang sửa. */
  type: "article" | "destination" | "food" | "event" | "course" | "album" | "category" | "banner";
  id: string;
  title: string;
  /** Ảnh được dùng làm gì ở nội dung đó. */
  as: string;
}

/**
 * Tìm mọi nội dung (chưa xóa) đang dùng ảnh: ảnh bìa, ảnh chia sẻ, ảnh chèn
 * trong nội dung, ảnh trong album, ảnh banner. Web hiện danh sách này trong
 * hộp xác nhận trước khi xóa — xóa ảnh là xóa luôn file trên Cloudinary, các
 * chỗ đang dùng sẽ mất ảnh.
 */
async function findMediaUsages(media: { id: string; url: string }): Promise<MediaUsage[]> {
  const url = media.url;
  const alive = { deletedAt: null };
  const contentMatch = (extra: Record<string, unknown>[] = []) => ({
    ...alive,
    OR: [{ coverImageUrl: url }, { ogImageUrl: url }, { contentHtml: { contains: url } }, ...extra],
  });
  const usedAs = (row: { coverImageUrl?: string | null; ogImageUrl?: string | null }) =>
    row.coverImageUrl === url ? "Ảnh bìa" : row.ogImageUrl === url ? "Ảnh chia sẻ" : "Ảnh trong nội dung";
  const pick = { id: true, coverImageUrl: true, ogImageUrl: true } as const;

  const [articles, destinations, foods, events, courses, albums, inAlbums, categories, banners] =
    await Promise.all([
      prisma.article.findMany({ where: contentMatch(), select: { ...pick, title: true, type: true } }),
      prisma.destination.findMany({ where: contentMatch(), select: { ...pick, name: true } }),
      prisma.food.findMany({ where: contentMatch(), select: { ...pick, name: true } }),
      prisma.event.findMany({ where: contentMatch(), select: { ...pick, name: true } }),
      prisma.learningCourse.findMany({
        where: { ...alive, OR: [{ coverImageUrl: url }, { ogImageUrl: url }] },
        select: { ...pick, title: true },
      }),
      prisma.album.findMany({
        where: { ...alive, OR: [{ coverImageUrl: url }, { ogImageUrl: url }] },
        select: { ...pick, title: true },
      }),
      prisma.albumMedia.findMany({
        where: { mediaId: media.id, album: alive },
        select: { album: { select: { id: true, title: true } } },
      }),
      prisma.category.findMany({ where: { ...alive, coverImageUrl: url }, select: { id: true, name: true } }),
      prisma.banner.findMany({
        where: { ...alive, OR: [{ imageUrl: url }, { mobileImageUrl: url }] },
        select: { id: true, title: true, imageUrl: true },
      }),
    ]);

  return [
    ...articles.map((x) => ({ type: "article" as const, id: x.id, title: x.title, as: usedAs(x) })),
    ...destinations.map((x) => ({ type: "destination" as const, id: x.id, title: x.name, as: usedAs(x) })),
    ...foods.map((x) => ({ type: "food" as const, id: x.id, title: x.name, as: usedAs(x) })),
    ...events.map((x) => ({ type: "event" as const, id: x.id, title: x.name, as: usedAs(x) })),
    ...courses.map((x) => ({ type: "course" as const, id: x.id, title: x.title, as: usedAs(x) })),
    ...albums.map((x) => ({ type: "album" as const, id: x.id, title: x.title, as: usedAs(x) })),
    ...inAlbums.map((x) => ({ type: "album" as const, id: x.album.id, title: x.album.title, as: "Ảnh trong album" })),
    ...categories.map((x) => ({ type: "category" as const, id: x.id, title: x.name, as: "Ảnh danh mục" })),
    ...banners.map((x) => ({
      type: "banner" as const, id: x.id, title: x.title,
      as: x.imageUrl === url ? "Ảnh banner (máy tính)" : "Ảnh banner (điện thoại)",
    })),
  ];
}

mediaRouter.get("/:id/usages", async (req, res, next) => {
  try {
    const media = await prisma.media.findFirst({ where: { id: req.params.id, deletedAt: null } });
    if (!media) throw ApiError.notFound("Không tìm thấy file này");
    sendData(res, await findMediaUsages(media));
  } catch (error) {
    next(error);
  }
});

mediaRouter.delete("/:id", requireAdmin, async (req, res, next) => {
  try {
    const media = await prisma.media.findFirst({ where: { id: req.params.id } });
    if (!media) throw ApiError.notFound("Không tìm thấy file này");

    // Xóa trên Cloudinary trước để không giữ file rác chiếm dung lượng,
    // nhưng không để lỗi ở đó chặn việc xóa bản ghi trong database.
    if (media.publicId && env.hasCloudinary) {
      try {
        await cloudinary.uploader.destroy(media.publicId);
      } catch {
        // Bỏ qua: file có thể đã bị xóa thủ công trên Cloudinary.
      }
    }

    await prisma.media.update({
      where: { id: media.id },
      data: { deletedAt: new Date() },
    });

    sendData(res, { deleted: true });
  } catch (error) {
    next(error);
  }
});
