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
  is_recommended?: boolean;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

/**
 * Get articles filtered by status
 * @param status - Article status filter (default: 'processed')
 * @returns Promise<Article[]>
 */
export async function getArticles(status: string = 'processed'): Promise<Article[]> {
  const response = await fetch(`${API_BASE_URL}/articles?status=${status}`);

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
