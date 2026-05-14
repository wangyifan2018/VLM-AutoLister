"use client";

import * as React from "react";
import Image from "next/image";
import {
  Copy,
  ImagePlus,
  Loader2,
  Sparkles,
  Terminal,
} from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  fetchChannelConstraints,
  fileToBase64,
  generateListing,
  generateListingStream,
  getApiBaseUrl,
  useListingNdjsonStream,
  type ChannelConstraintsDto,
  type ListingResponse,
} from "@/lib/listing-api";
import {
  clearSessionApiKey,
  getSessionApiKey,
  setSessionApiKey,
} from "@/lib/api-session-key";

type Platform = "amazon" | "shopify" | "tiktok" | "xiaohongshu";
type Language = "en" | "de" | "fr" | "zh";
type Tone = "professional" | "catchy" | "seo" | "grass";

async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

export function ListingDashboard() {
  const [imageFile, setImageFile] = React.useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = React.useState<string | null>(null);
  const [isDragging, setIsDragging] = React.useState(false);
  const [platform, setPlatform] = React.useState<Platform>("xiaohongshu");
  const [language, setLanguage] = React.useState<Language>("zh");
  const [tone, setTone] = React.useState<Tone>("grass");
  const [loading, setLoading] = React.useState(false);
  const [listing, setListing] = React.useState<ListingResponse | null>(null);
  const [limits, setLimits] = React.useState<ChannelConstraintsDto | null>(null);
  const [accessKeyDraft, setAccessKeyDraft] = React.useState("");
  const fileInputRef = React.useRef<HTMLInputElement>(null);
  const useStream = useListingNdjsonStream();

  React.useEffect(() => {
    setAccessKeyDraft(getSessionApiKey());
  }, []);

  React.useEffect(() => {
    if (!imageFile) {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(imageFile);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [imageFile]);

  React.useEffect(() => {
    let cancelled = false;
    void fetchChannelConstraints(platform)
      .then((c) => {
        if (!cancelled) setLimits(c);
      })
      .catch(() => {
        if (!cancelled) {
          setLimits(null);
          toast.warning("无法获取平台约束信息，字数上限提示将不显示");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [platform]);

  const onFiles = React.useCallback((files: FileList | null) => {
    const f = files?.[0];
    if (!f || !f.type.startsWith("image/")) return;
    setImageFile(f);
  }, []);

  const handleGenerate = async () => {
    if (!imageFile) {
      toast.error("请先上传商品图片");
      return;
    }

    setLoading(true);
    setListing(null);

    try {
      const image_base64 = await fileToBase64(imageFile);
      const payload = {
        image_base64,
        platform,
        language,
        tone,
      };
      const data = useStream
        ? await generateListingStream(payload, (step) => {
            toast.message(`阶段: ${step}`, { id: "gen-progress" });
          })
        : await generateListing(payload);
      setListing(data);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "生成失败，请检查后端是否已启动";
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const copyBlock = async (text: string) => {
    const ok = await copyText(text);
    if (ok) toast.success("Copied!");
    else toast.error("无法写入剪贴板");
  };

  const isXhs = platform === "xiaohongshu";

  React.useEffect(() => {
    if (isXhs) {
      document.documentElement.setAttribute("data-platform", "xiaohongshu");
    } else {
      document.documentElement.removeAttribute("data-platform");
    }
  }, [isXhs]);

  const keywordsDisplay = listing
    ? (isXhs
        ? listing.keywords.map((k) => `#${k}`).join("  ")
        : listing.keywords.join(", "))
    : "";

  const cardLabels = isXhs
    ? {
        title: "笔记标题",
        titleDesc: "含 emoji 的吸睛标题，前 10 字决定点击率。",
        bullets: "核心卖点",
        bulletsDesc: "3-5 条 emoji 开头的简短卖点。",
        description: "笔记正文",
        descriptionDesc: "三段式种草体：痛点共情 → 产品解析 → 互动引导。",
        keywords: "话题标签",
        keywordsDesc: "品类词 + 场景词 + 泛流量词，点击即可复制。",
      }
    : {
        title: "SEO Title",
        titleDesc: "High-intent title for search and click-through.",
        bullets: "Bullet points",
        bulletsDesc: "Five scannable value props.",
        description: "Product description",
        descriptionDesc: "Long-form narrative for PDP.",
        keywords: "Search keywords",
        keywordsDesc: "Comma-separated index hints.",
      };

  return (
    <div className="relative flex min-h-screen flex-col overflow-hidden bg-background">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 opacity-[0.35]"
        style={{
          backgroundImage: `
            linear-gradient(to right, oklch(0.985 0 0 / 0.06) 1px, transparent 1px),
            linear-gradient(to bottom, oklch(0.985 0 0 / 0.06) 1px, transparent 1px)
          `,
          backgroundSize: "48px 48px",
        }}
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -top-40 left-1/2 h-[420px] w-[min(90vw,720px)] -translate-x-1/2 rounded-full bg-primary/15 blur-3xl"
      />

      <header className="relative z-10 border-b border-border/80 bg-background/80 px-6 py-4 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-lg border border-primary/30 bg-primary/10 text-primary shadow-[0_0_24px_-4px_var(--color-primary)]">
              <Terminal className="size-5" aria-hidden />
            </div>
            <div>
              <h1 className="font-heading text-lg font-semibold tracking-tight text-foreground">
                VLM-AutoLister
              </h1>
              <p className="text-xs text-muted-foreground">
                {isXhs
                  ? "小红书种草文案生成器 · AI 驱动"
                  : "Vision-language listing lab · dark workspace"}
              </p>
            </div>
          </div>
          <div
            aria-live="polite"
            aria-atomic="true"
            className={`flex items-center gap-2 rounded-full border px-3 py-1 font-mono text-[11px] text-muted-foreground ${
              loading
                ? "border-amber-500/40 bg-amber-500/10 text-amber-200"
                : "border-border/80 bg-muted/40"
            }`}
          >
            <span
              aria-hidden
              className={`size-1.5 rounded-full ${
                loading
                  ? "animate-pulse bg-amber-400 shadow-[0_0_10px_oklch(0.78_0.15_85)]"
                  : "bg-emerald-400 shadow-[0_0_10px_oklch(0.72_0.17_160)]"
              }`}
            />
            {loading ? "pipeline · 推理中" : "pipeline · idle"}
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto flex w-full max-w-[1600px] flex-1 flex-col gap-0 lg:flex-row">
        <aside className="flex w-full shrink-0 flex-col gap-6 border-border/80 p-6 lg:w-1/3 lg:border-r lg:pb-10">
          <div>
            <h2 className="font-heading text-sm font-medium tracking-wide text-foreground uppercase">
              {isXhs ? "上传图片" : "Input"}
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              {isXhs
                ? "拍摄或上传商品图，选择语气后一键生成。"
                : "Drop a product photo. Configure channel, locale, and voice."}
            </p>
          </div>

          <div className="space-y-2 rounded-lg border border-border/60 bg-muted/20 p-3">
            <label
              htmlFor="access-api-key"
              className="text-xs font-medium tracking-wide text-muted-foreground uppercase"
            >
              {isXhs ? "访问密钥" : "Access key"}
            </label>
            <Input
              id="access-api-key"
              type="password"
              name="access-api-key"
              autoComplete="off"
              spellCheck={false}
              placeholder={isXhs ? "与后端 API_KEYS 一致" : "Same as server API_KEYS"}
              aria-describedby="access-api-key-hint"
              value={accessKeyDraft}
              onChange={(e) => setAccessKeyDraft(e.target.value)}
              disabled={loading}
              className="h-9"
            />
            <p id="access-api-key-hint" className="text-[11px] leading-snug text-muted-foreground">
              {isXhs
                ? "仅在当前浏览器标签页保存；关闭标签后需重新输入。页面内输入优先于部署环境里的 NEXT_PUBLIC_API_KEY。"
                : "Stored in this tab’s session only. In-page key overrides NEXT_PUBLIC_API_KEY when set."}
            </p>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="secondary"
                size="sm"
                className="h-8"
                disabled={loading}
                onClick={() => {
                  setSessionApiKey(accessKeyDraft);
                  setAccessKeyDraft(getSessionApiKey());
                  toast.success(isXhs ? "已保存访问密钥" : "Access key saved");
                }}
              >
                {isXhs ? "保存密钥" : "Save key"}
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-8"
                disabled={loading}
                onClick={() => {
                  clearSessionApiKey();
                  setAccessKeyDraft("");
                  toast.message(isXhs ? "已清除本标签页的密钥" : "Cleared session key");
                }}
              >
                {isXhs ? "清除" : "Clear"}
              </Button>
            </div>
          </div>

          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            className="sr-only"
            onChange={(e) => onFiles(e.target.files)}
          />

          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            onDragEnter={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragOver={(e) => {
              e.preventDefault();
              e.dataTransfer.dropEffect = "copy";
            }}
            onDragLeave={(e) => {
              e.preventDefault();
              if (e.currentTarget.contains(e.relatedTarget as Node)) return;
              setIsDragging(false);
            }}
            onDrop={(e) => {
              e.preventDefault();
              setIsDragging(false);
              onFiles(e.dataTransfer.files);
            }}
            className={[
              "group relative flex min-h-[200px] cursor-pointer flex-col items-center justify-center gap-3 overflow-hidden rounded-xl border-2 border-dashed px-4 py-8 text-center transition-all outline-none",
              "border-border bg-card/40 ring-1 ring-foreground/5 hover:border-primary/50 hover:bg-card/70 hover:ring-primary/20",
              "focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/40",
              isDragging && "border-primary bg-primary/5 ring-2 ring-primary/30",
            ].join(" ")}
          >
            {previewUrl ? (
              <Image
                src={previewUrl}
                alt="Upload preview"
                width={800}
                height={600}
                unoptimized
                className="max-h-40 w-full rounded-lg object-contain shadow-sm"
              />
            ) : (
              <>
                <div className="flex size-14 items-center justify-center rounded-full border border-border bg-muted/50 text-muted-foreground transition-colors group-hover:border-primary/40 group-hover:text-primary">
                  <ImagePlus className="size-7" aria-hidden />
                </div>
                <div>
                  <p className="text-sm font-medium text-foreground">
                    Drag &amp; drop image
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    or click to browse · PNG / JPG / WebP
                  </p>
                </div>
              </>
            )}
          </button>

          <div className="space-y-4">
            <div className="space-y-2">
              <label
                htmlFor="select-platform"
                className="text-xs font-medium tracking-wide text-muted-foreground uppercase"
              >
                Target platform
              </label>
              <Select
                value={platform}
                onValueChange={(v) => {
                  setPlatform(v as Platform);
                  if (v === "xiaohongshu") setLanguage("zh");
                }}
                disabled={loading}
              >
                <SelectTrigger id="select-platform" className="w-full min-w-0">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="amazon">Amazon</SelectItem>
                  <SelectItem value="shopify">Shopify</SelectItem>
                  <SelectItem value="tiktok">TikTok Shop</SelectItem>
                  <SelectItem value="xiaohongshu">小红书</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <label
                htmlFor="select-language"
                className="text-xs font-medium tracking-wide text-muted-foreground uppercase"
              >
                Target language
              </label>
              <Select
                value={language}
                onValueChange={(v) => setLanguage(v as Language)}
                disabled={loading}
              >
                <SelectTrigger id="select-language" className="w-full min-w-0">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="en">English</SelectItem>
                  <SelectItem value="de">German</SelectItem>
                  <SelectItem value="fr">French</SelectItem>
                  <SelectItem value="zh">中文</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <label
                htmlFor="select-tone"
                className="text-xs font-medium tracking-wide text-muted-foreground uppercase"
              >
                Tone of voice
              </label>
              <Select
                value={tone}
                onValueChange={(v) => setTone(v as Tone)}
                disabled={loading}
              >
                <SelectTrigger id="select-tone" className="w-full min-w-0">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="professional">Professional</SelectItem>
                  <SelectItem value="catchy">Catchy</SelectItem>
                  <SelectItem value="seo">SEO-Optimized</SelectItem>
                  <SelectItem value="grass">种草体</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="mt-auto flex flex-col gap-2 pt-2">
            <Button
              type="button"
              className="h-12 w-full gap-2 text-base font-semibold shadow-[0_0_32px_-8px_var(--color-primary)]"
              size="lg"
              disabled={loading || !imageFile}
              onClick={() => void handleGenerate()}
            >
              {loading ? (
                <>
                  <Loader2 className="size-5 shrink-0 animate-spin" aria-hidden />
                  <span className="truncate">AI 正在观察商品细节...</span>
                </>
              ) : (
                <>
                  <Sparkles className="size-5 shrink-0" aria-hidden />
                  {isXhs ? "生成种草文案" : "Generate listing"}
                </>
              )}
            </Button>
            <p className="text-center text-[11px] text-muted-foreground">
              API:{" "}
              <span className="font-mono text-foreground/80">
                {getApiBaseUrl()}
              </span>
            </p>
          </div>
        </aside>

        <section className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-6 lg:w-2/3 lg:pb-10">
          <div>
            <h2 className="font-heading text-sm font-medium tracking-wide text-foreground uppercase">
              {isXhs ? "生成结果" : "Output"}
            </h2>
            <p className="mt-1 text-xs text-muted-foreground">
              {isXhs
                ? "点击卡片右上角一键复制，直接粘贴到小红书发布页。"
                : "Structured listing blocks with one-click copy."}
            </p>
          </div>

          {loading ? (
            <div className="flex flex-col gap-4 pb-4">
              <ListingCardSkeleton variant="title" isXhs={isXhs} />
              <ListingCardSkeleton variant="bullets" isXhs={isXhs} />
              <ListingCardSkeleton variant="description" isXhs={isXhs} />
              <ListingCardSkeleton variant="keywords" isXhs={isXhs} />
            </div>
          ) : listing ? (
            <div className="flex flex-col gap-4 pb-4">
              <ListingCard
                title={cardLabels.title}
                description={cardLabels.titleDesc}
                body={
                  <p className="font-mono text-sm leading-relaxed text-card-foreground">
                    {listing.title}
                  </p>
                }
                footer={
                  limits ? (
                    <p className="mt-2 text-xs text-muted-foreground">
                      {listing.title.length} / {limits.max_title_len}{" "}
                      {isXhs ? "字" : "chars"}
                    </p>
                  ) : null
                }
                onCopy={() => void copyBlock(listing.title)}
              />
              <ListingCard
                title={cardLabels.bullets}
                description={cardLabels.bulletsDesc}
                body={
                  <ul className="list-inside list-disc space-y-2 pl-1 font-mono text-sm leading-relaxed text-card-foreground">
                    {listing.bullet_points.map((b, i) => (
                      <li key={i}>{b}</li>
                    ))}
                  </ul>
                }
                onCopy={() =>
                  void copyBlock(
                    listing.bullet_points.map((b) => `• ${b}`).join("\n")
                  )
                }
              />
              <ListingCard
                title={cardLabels.description}
                description={cardLabels.descriptionDesc}
                body={
                  <div className="whitespace-pre-wrap font-mono text-sm leading-relaxed text-card-foreground">
                    {listing.description}
                  </div>
                }
                footer={
                  limits?.max_description_chars != null ? (
                    <p className="mt-2 text-xs text-muted-foreground">
                      {listing.description.length} / {limits.max_description_chars}{" "}
                      {isXhs ? "字" : "chars"}
                    </p>
                  ) : null
                }
                onCopy={() => void copyBlock(listing.description)}
              />
              <ListingCard
                title={cardLabels.keywords}
                description={cardLabels.keywordsDesc}
                body={
                  <p className="font-mono text-sm leading-relaxed text-card-foreground">
                    {keywordsDisplay}
                  </p>
                }
                footer={
                  limits?.max_keyword_phrases != null ? (
                    <p className="mt-2 text-xs text-muted-foreground">
                      {listing.keywords.length} / {limits.max_keyword_phrases}{" "}
                      {isXhs ? "个标签" : "keywords"}
                    </p>
                  ) : null
                }
                onCopy={() => void copyBlock(keywordsDisplay)}
              />
            </div>
          ) : (
            <div className="flex flex-1 flex-col items-center justify-center rounded-xl border border-dashed border-border/80 bg-muted/20 py-20 text-center">
              <Terminal className="mb-3 size-10 text-muted-foreground" aria-hidden />
              {isXhs ? (
                <p className="max-w-sm text-sm text-muted-foreground">
                  上传商品图片，点击{" "}
                  <span className="font-mono text-foreground">生成种草文案</span>{" "}
                  即可输出小红书标题、核心卖点、正文和话题标签。
                </p>
              ) : (
                <p className="max-w-sm text-sm text-muted-foreground">
                  Run{" "}
                  <span className="font-mono text-foreground">Generate listing</span>{" "}
                  to populate SEO title, bullets, description, and keywords.
                </p>
              )}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function ListingCardSkeleton({
  variant,
  isXhs = false,
}: {
  variant: "title" | "bullets" | "description" | "keywords";
  isXhs?: boolean;
}) {
  const metaEn: Record<typeof variant, { title: string; desc: string }> = {
    title: { title: "SEO Title", desc: "High-intent title for search and click-through." },
    bullets: { title: "Bullet points", desc: "Five scannable value props." },
    description: { title: "Product description", desc: "Long-form narrative for PDP." },
    keywords: { title: "Search keywords", desc: "Comma-separated index hints." },
  };
  const metaXhs: Record<typeof variant, { title: string; desc: string }> = {
    title: { title: "笔记标题", desc: "含 emoji 的吸睛标题。" },
    bullets: { title: "核心卖点", desc: "3-5 条简短有力的卖点。" },
    description: { title: "笔记正文", desc: "三段式种草正文生成中…" },
    keywords: { title: "话题标签", desc: "品类词 + 场景词 + 泛流量词。" },
  };
  const m = (isXhs ? metaXhs : metaEn)[variant];

  return (
    <Card className="border-border/80 bg-card/60 shadow-sm ring-1 ring-foreground/5 backdrop-blur-sm">
      <CardHeader className="border-b border-border/60 pb-4">
        <div className="space-y-2">
          <div className="font-heading text-base leading-snug font-medium">
            <Skeleton className="h-5 w-40" />
          </div>
          <div>
            <Skeleton className="h-3.5 w-64 max-w-full" />
          </div>
        </div>
        <CardAction>
          <Skeleton className="size-8 shrink-0 rounded-lg" />
        </CardAction>
      </CardHeader>
      <CardContent className="space-y-2 pt-2" aria-hidden>
        {variant === "title" && (
          <>
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-[80%] max-w-[90%]" />
          </>
        )}
        {variant === "bullets" && (
          <>
            {[1, 2, 3, 4, 5].map((i) => (
              <Skeleton key={i} className="h-4 w-full" />
            ))}
          </>
        )}
        {variant === "description" && (
          <>
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-[92%] max-w-[95%]" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-[72%] max-w-[80%]" />
          </>
        )}
        {variant === "keywords" && (
          <>
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-[88%] max-w-[92%]" />
          </>
        )}
      </CardContent>
      <span className="sr-only">Loading {m.title}: {m.desc}</span>
    </Card>
  );
}

function ListingCard(props: {
  title: string;
  description: string;
  body: React.ReactNode;
  onCopy: () => void;
  footer?: React.ReactNode;
}) {
  const { title, description, body, onCopy, footer } = props;

  return (
    <Card className="border-border/80 bg-card/60 shadow-sm ring-1 ring-foreground/5 backdrop-blur-sm">
      <CardHeader className="border-b border-border/60 pb-4">
        <div className="space-y-1">
          <CardTitle>{title}</CardTitle>
          <CardDescription>{description}</CardDescription>
        </div>
        <CardAction>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            className="shrink-0 border-border/80 bg-background/50"
            onClick={onCopy}
            aria-label={`Copy ${title}`}
          >
            <Copy className="size-4" aria-hidden />
          </Button>
        </CardAction>
      </CardHeader>
      <CardContent className="pt-2">
        {body}
        {footer}
      </CardContent>
    </Card>
  );
}
