/**
 * API client for article-related endpoints
 */

export interface Article {
  id: number;
  title: string;
  summary: string;
  source: string;
  published_at: string;
  status: string;
  url: string;
  image_url?: string | null;
  is_recommended?: boolean;
}

export interface ArticleDetail extends Article {
  translated_content: string;
  preview_html: string;
  content: string;
  /** 与发到微信草稿箱一致的标题（可能短于 title） */
  wechat_title: string;
  wechat_article_url?: string | null;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

/**
 * Get articles filtered by status
 * @param status - Article status filter (default: 'processed')
 * @returns Promise<Article[]>
 */
export async function getArticles(status: string = 'processed'): Promise<Article[]> {
  const response = await fetch(`${API_BASE_URL}/articles/?status=${status}`);

  if (!response.ok) {
    throw new Error(`Failed to fetch articles: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Get recommended articles (24h window + 500-3000 char content)
 * @returns Promise<Article[]>
 */
export async function getRecommendedArticles(): Promise<Article[]> {
  const response = await fetch(`${API_BASE_URL}/articles/recommended`);

  if (!response.ok) {
    throw new Error(`Failed to fetch recommended articles: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Get a single article by ID with full content for preview
 * @param id - Article unique identifier
 * @returns Promise<ArticleDetail>
 */
export async function getArticleById(id: number): Promise<ArticleDetail> {
  const response = await fetch(`${API_BASE_URL}/articles/${id}`);

  if (!response.ok) {
    if (response.status === 404) {
      throw new Error('文章不存在');
    }
    throw new Error(`Failed to fetch article: ${response.statusText}`);
  }

  return response.json();
}

export interface PublishResult {
  success: boolean;
  message: string;
  media_id?: string | null;
  wechat_title?: string | null;
  wechat_article_url?: string | null;
  draft_only: boolean;
}

function authHeaders(token: string): HeadersInit {
  return {
    'Content-Type': 'application/json',
    Authorization: `Bearer ${token}`,
  };
}

export async function updateArticleStatus(
  id: number,
  status: string,
  token: string
): Promise<ArticleDetail> {
  const response = await fetch(`${API_BASE_URL}/articles/${id}/status`, {
    method: 'PUT',
    headers: authHeaders(token),
    body: JSON.stringify({ status }),
  });

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error('认证失败，请重新登录');
    }
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || '更新失败');
  }

  return response.json();
}

export async function publishArticleToWechat(
  id: number,
  token: string
): Promise<PublishResult> {
  const response = await fetch(`${API_BASE_URL}/articles/${id}/publish`, {
    method: 'POST',
    headers: authHeaders(token),
  });

  if (!response.ok) {
    if (response.status === 401) {
      throw new Error('认证失败，请重新登录');
    }
    const err = await response.json().catch(() => ({}));
    const detail = err.detail;
    throw new Error(
      typeof detail === 'string' ? detail : '发布到微信公众号失败'
    );
  }

  return response.json();
}
