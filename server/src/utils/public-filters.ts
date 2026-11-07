import { prisma } from "../config/prisma";

/**
 * Điều kiện "nội dung đang hiển thị công khai".
 *
 * Bài đặt lịch tự lên sóng khi tới giờ nhờ điều kiện publishedAt <= now,
 * nên không cần job chạy nền kiểm tra định kỳ.
 */
export function publicWhere() {
  return {
    deletedAt: null,
    status: "published" as const,
    publishedAt: { lte: new Date() },
  };
}

/** Chỉ lọc xóa mềm — dùng cho danh mục, banner, settings. */
export const notDeleted = { deletedAt: null };

/* ---------- Tìm kiếm không phân biệt hoa thường và dấu ---------- */

/**
 * Bảng được tìm kiếm: tên bảng trong database và các cột (tên trường Prisma →
 * tên cột). Tên bảng/cột ghép thẳng vào câu SQL nên CHỈ lấy từ danh sách cố
 * định này, không bao giờ từ dữ liệu người dùng gửi lên.
 */
const SEARCHABLE = {
  destination: { table: "destinations", columns: { name: "name", summary: "summary" } },
  article: { table: "articles", columns: { title: "title", excerpt: "excerpt" } },
  food: { table: "foods", columns: { name: "name", summary: "summary" } },
  event: { table: "events", columns: { name: "name", summary: "summary" } },
  learningCourse: { table: "learning_courses", columns: { title: "title", description: "description" } },
  album: { table: "albums", columns: { title: "title", description: "description" } },
  category: { table: "categories", columns: { name: "name", description: "description" } },
  banner: { table: "banners", columns: { title: "title", subtitle: "subtitle" } },
  media: { table: "media", columns: { fileName: "file_name", altText: "alt_text" } },
} as const;

export type SearchableModel = keyof typeof SEARCHABLE;

/** Thoát ký tự đặc biệt của LIKE để "100%" không thành ký tự đại diện. */
const escapeLike = (value: string) => value.replace(/[\\%_]/g, (c) => `\\${c}`);

/**
 * Điều kiện tìm từ khóa trên các cột, không phân biệt hoa thường và dấu tiếng
 * Việt: "son doong" khớp "Sơn Đoòng", "chao hau" khớp "Cháo hàu". Trả về
 * { id: { in: [...] } } để ghép vào where của Prisma cùng các điều kiện khác
 * (trạng thái, xóa mềm, danh mục…); không có từ khóa thì trả undefined.
 *
 * Prisma không gọi được hàm unaccent của Postgres trong where, nên lấy id
 * bằng một câu SQL riêng (extension unaccent, migration 20261107090000).
 */
export async function searchOn<M extends SearchableModel>(
  model: M,
  fields: readonly (keyof (typeof SEARCHABLE)[M]["columns"])[],
  keyword?: string,
): Promise<{ id: { in: string[] } } | undefined> {
  const value = keyword?.trim();
  if (!value) return undefined;

  const { table, columns } = SEARCHABLE[model];
  const conditions = fields
    .map((field) => {
      const column = (columns as Record<string, string>)[field as string];
      if (!column) throw new Error(`Cột ${String(field)} của ${model} không nằm trong danh sách tìm kiếm`);
      return `unaccent(coalesce("${column}", '')) ILIKE unaccent($1)`;
    })
    .join(" OR ");

  const rows = await prisma.$queryRawUnsafe<{ id: string }[]>(
    `SELECT id FROM "${table}" WHERE ${conditions}`,
    `%${escapeLike(value)}%`,
  );
  return { id: { in: rows.map((row) => row.id) } };
}
