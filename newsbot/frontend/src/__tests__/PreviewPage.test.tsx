import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import PreviewPage from '../pages/PreviewPage';
import * as articlesApi from '../api/articles';

const theme = createTheme();

const mockArticleDetail = {
  id: 1,
  title: 'Preview Test Article',
  summary: '摘要',
  source: 'techcrunch',
  published_at: '2026-05-18T10:00:00Z',
  status: 'processed',
  url: 'https://techcrunch.com/test',
  translated_content: '# 标题\n\n正文内容',
  content: 'Original content',
};

function renderPreviewPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <MemoryRouter initialEntries={['/articles/1']}>
          <Routes>
            <Route path="/articles/:id" element={<PreviewPage />} />
          </Routes>
        </MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

describe('PreviewPage', () => {
  beforeEach(() => {
    vi.spyOn(articlesApi, 'getArticleById').mockResolvedValue(mockArticleDetail);
  });

  it('renders preview page with article content', async () => {
    renderPreviewPage();

    await waitFor(() => {
      expect(screen.getByText('Preview Test Article')).toBeInTheDocument();
    });

    expect(screen.getByText(/正文内容/)).toBeInTheDocument();
    expect(screen.getByText(/TechCrunch/)).toBeInTheDocument();
  });

  it('renders back button for navigation', async () => {
    renderPreviewPage();

    await waitFor(() => {
      expect(screen.getByLabelText('返回')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByLabelText('返回'));
    expect(screen.getByLabelText('返回')).toBeInTheDocument();
  });
});
