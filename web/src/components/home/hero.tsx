import { ButtonLink } from "@/components/ui";
import type { Banner } from "@/lib/queries";

/**
 * Hero trang chủ.
 *
 * Có banner vị trí "home_hero" đang bật (Quản trị → Banner) thì dùng banner
 * đầu tiên: ảnh nền, tiêu đề, dòng phụ, nút dẫn tới liên kết của banner.
 * Không có thì dùng nền tranh vẽ SVG kèm slogan — tải tức thì và không phụ
 * thuộc việc admin đã tải ảnh lên hay chưa.
 */
export function Hero({ slogan, banner }: { slogan: string; banner?: Banner }) {
  if (banner?.imageUrl) return <BannerHero banner={banner} />;
  return (
    <section className="relative overflow-hidden bg-abyss text-white">
      <svg
        viewBox="0 0 1440 620"
        preserveAspectRatio="xMidYMid slice"
        className="absolute inset-0 h-full w-full"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="hero-sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0d1114" />
            <stop offset="60%" stopColor="#1b2227" />
            <stop offset="100%" stopColor="#2b3339" />
          </linearGradient>
        </defs>
        <rect width="1440" height="620" fill="url(#hero-sky)" />
        <circle cx="1180" cy="130" r="48" fill="#c3ccd2" opacity="0.26" />
        <path d="M0 430 L170 300 L300 400 L430 268 L600 430 Z" fill="#0d1114" opacity="0.75" />
        <path d="M360 460 L540 300 L700 420 L860 250 L1040 460 Z" fill="#15191d" opacity="0.85" />
        <path
          d="M900 470 L1080 330 L1240 440 L1440 320 L1440 620 L900 620 Z"
          fill="#1c2126"
          opacity="0.9"
        />
        <path
          d="M0 520 Q360 490 720 520 T1440 520 L1440 620 L0 620 Z"
          fill="#39454d"
          opacity="0.6"
        />
      </svg>

      <div className="container-page relative py-24 md:py-32">
        <p className="mb-2.5 text-[13px] font-semibold uppercase tracking-[0.14em] text-silver">
          Vương quốc hang động · Biển Nhật Lệ · Phong Nha — Kẻ Bàng
        </p>
        <h1 className="max-w-[16ch] font-serif text-[40px] font-semibold leading-[1.08] tracking-[-0.015em] md:text-[62px]">
          {slogan}
        </h1>
        <p className="mt-5 max-w-[56ch] text-[17px] leading-relaxed text-silver md:text-[19px]">
          Nơi lưu giữ và lan tỏa hình ảnh Quảng Bình — từ lòng hang sâu nhất thế giới
          đến bát cháo hàu bên sông Nhật Lệ.
        </p>
        <div className="mt-8 flex flex-wrap gap-3.5">
          <ButtonLink href="/diem-den" variant="light">
            Khám phá điểm đến
          </ButtonLink>
          <ButtonLink
            href="/van-hoa"
            variant="ghost"
            className="border-white/45 text-white hover:border-white"
          >
            Đọc câu chuyện
          </ButtonLink>
        </div>
      </div>
    </section>
  );
}

function BannerHero({ banner }: { banner: Banner }) {
  return (
    <section className="relative overflow-hidden bg-abyss text-white">
      <picture>
        {banner.mobileImageUrl ? (
          <source media="(max-width: 767px)" srcSet={banner.mobileImageUrl} />
        ) : null}
        {/* eslint-disable-next-line @next/next/no-img-element -- ảnh từ Cloudinary, đã tối ưu sẵn */}
        <img
          src={banner.imageUrl!}
          alt=""
          className="absolute inset-0 h-full w-full object-cover"
          fetchPriority="high"
        />
      </picture>
      {/* Lớp tối để chữ trắng luôn đọc được trên mọi ảnh */}
      <div className="absolute inset-0 bg-gradient-to-r from-abyss/85 via-abyss/55 to-abyss/20" aria-hidden="true" />

      <div className="container-page relative py-24 md:py-32">
        <h1 className="max-w-[18ch] font-serif text-[40px] font-semibold leading-[1.08] tracking-[-0.015em] md:text-[62px]">
          {banner.title}
        </h1>
        {banner.subtitle ? (
          <p className="mt-5 max-w-[56ch] text-[17px] leading-relaxed text-silver md:text-[19px]">
            {banner.subtitle}
          </p>
        ) : null}
        <div className="mt-8 flex flex-wrap gap-3.5">
          {banner.linkUrl ? (
            <ButtonLink href={banner.linkUrl} variant="light">
              Xem chi tiết
            </ButtonLink>
          ) : null}
          <ButtonLink
            href="/diem-den"
            variant={banner.linkUrl ? "ghost" : "light"}
            className={banner.linkUrl ? "border-white/45 text-white hover:border-white" : undefined}
          >
            Khám phá điểm đến
          </ButtonLink>
        </div>
      </div>
    </section>
  );
}

/** Dải banner giữa trang chủ (vị trí "home_middle"). Có liên kết thì cả dải bấm được. */
export function BannerStrip({ banner }: { banner: Banner }) {
  const body = (
    <div className="relative overflow-hidden rounded-[12px] bg-abyss text-white">
      {banner.imageUrl ? (
        <picture>
          {banner.mobileImageUrl ? (
            <source media="(max-width: 767px)" srcSet={banner.mobileImageUrl} />
          ) : null}
          {/* eslint-disable-next-line @next/next/no-img-element -- ảnh từ Cloudinary, đã tối ưu sẵn */}
          <img src={banner.imageUrl} alt="" className="absolute inset-0 h-full w-full object-cover" loading="lazy" />
        </picture>
      ) : null}
      <div className="absolute inset-0 bg-gradient-to-r from-abyss/85 to-abyss/30" aria-hidden="true" />
      <div className="relative flex min-h-[200px] flex-col justify-center gap-2 p-7 md:p-10">
        <h2 className="max-w-[24ch] font-serif text-[26px] font-semibold leading-tight md:text-[32px]">{banner.title}</h2>
        {banner.subtitle ? <p className="max-w-[60ch] text-[16px] leading-relaxed text-silver">{banner.subtitle}</p> : null}
      </div>
    </div>
  );
  return (
    <section className="container-page py-10" aria-label={banner.title}>
      {banner.linkUrl ? (
        <a href={banner.linkUrl} className="block focus-visible:outline-offset-4">
          {body}
        </a>
      ) : (
        body
      )}
    </section>
  );
}
