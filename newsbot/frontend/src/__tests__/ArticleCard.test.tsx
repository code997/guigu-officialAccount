import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import ArticleCard from '../components/ArticleCard';
import { ThemeProvider, createTheme } from '@mui/material/styles';

const theme = createTheme();

const mockArticle = {
  id: 1,
  title: 'Test Article Title',
  summary: 'This is a test summary that should be displayed in the article card. ' + 'A'.repeat(200),
  source: 'techcrunch',
  published_at: '2026-05-18T10:00:00Z',
  status: 'processed',
  url: 'https://techcrunch.com/test',
  is_recommended: false,
};

const mockRecommendedArticle = {
  ...mockArticle,
  id: 2,
  title: 'Recommended Article',
  is_recommended: true,
};

describe('ArticleCard', () => {
  it('renders article card with all fields', () => {
    render(
      <ThemeProvider theme={theme}>
        <ArticleCard article={mockArticle} />
      </ThemeProvider>
    );

    // Check title
    expect(screen.getByText('Test Article Title')).toBeInTheDocument();

    // Check summary (at least part of it)
    expect(screen.getByText(/This is a test summary/)).toBeInTheDocument();

    // Check source
    expect(screen.getByText(/techcrunch/i)).toBeInTheDocument();

    // Check status badge
    expect(screen.getByText(/待审核/)).toBeInTheDocument();

    // Check preview button exists
    expect(screen.getByRole('button', { name: /预览/i })).toBeInTheDocument();
  });

  it('displays recommendation badge for recommended articles', () => {
    render(
      <ThemeProvider theme={theme}>
        <ArticleCard article={mockRecommendedArticle} />
      </ThemeProvider>
    );

    // Check for recommendation badge
    expect(screen.getByText(/推荐/)).toBeInTheDocument();
  });

  it('truncates summary to 200 characters on desktop', () => {
    // Mock desktop breakpoint
    Object.defineProperty(window, 'matchMedia', {
      writable: true,
      value: vi.fn().mockImplementation((query) => ({
        matches: query !== '(max-width: 768px)', // Desktop
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    });

    const longSummary = 'A'.repeat(300);
    const articleWithLongSummary = {
      ...mockArticle,
      summary: longSummary,
    };

    render(
      <ThemeProvider theme={theme}>
        <ArticleCard article={articleWithLongSummary} />
      </ThemeProvider>
    );

    // Summary should be truncated (check that full 300 chars are not displayed)
    const summaryElement = screen.getByText(/A+/);
    expect(summaryElement.textContent?.length).toBeLessThanOrEqual(203); // 200 + "..."
  });
});
