import { PolicyLayout } from "./PolicyLayout";
import { RichContentRenderer } from "./RichContentRenderer";
import type { PublicPageRecord } from "@/lib/pages";

interface CmsPublicPageProps {
  page: PublicPageRecord | null;
  fallback: {
    title: string;
    breadcrumb: string;
    description: string;
    content: string;
  };
}

export function CmsPublicPage({ page, fallback }: CmsPublicPageProps) {
  const title = page?.title || fallback.title;
  const description = page?.description || fallback.description;
  const content = page?.content || fallback.content;

  return (
    <PolicyLayout
      title={title}
      breadcrumb={fallback.breadcrumb}
      description={description}
    >
      <RichContentRenderer html={content} />
    </PolicyLayout>
  );
}
