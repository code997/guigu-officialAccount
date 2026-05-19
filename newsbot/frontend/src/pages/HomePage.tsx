import React, { useState } from 'react';
import {
  Container,
  CircularProgress,
  Box,
  Typography,
  Tabs,
  Tab,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import NavigationBar from '../components/NavigationBar';
import ArticleList from '../components/ArticleList';
import { getArticles } from '../api/articles';

const HomePage: React.FC = () => {
  const [tab, setTab] = useState(0);
  const status = tab === 0 ? 'processed' : 'published';

  const {
    data: articles,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['articles', status],
    queryFn: () => getArticles(status),
  });

  return (
    <>
      <NavigationBar />
      <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
          <Tab label="待审核" />
          <Tab label="已发布" />
        </Tabs>

        {isLoading && (
          <Box
            display="flex"
            justifyContent="center"
            alignItems="center"
            minHeight="50vh"
          >
            <CircularProgress />
          </Box>
        )}

        {error && (
          <Box
            display="flex"
            justifyContent="center"
            alignItems="center"
            minHeight="50vh"
          >
            <Typography color="error">
              加载文章失败：{error instanceof Error ? error.message : '未知错误'}
            </Typography>
          </Box>
        )}

        {articles && !isLoading && <ArticleList articles={articles} />}

        {articles && articles.length === 0 && !isLoading && (
          <Box
            display="flex"
            justifyContent="center"
            alignItems="center"
            minHeight="50vh"
          >
            <Typography variant="h6" color="text.secondary">
              {tab === 0 ? '暂无待审核文章' : '暂无已发布文章'}
            </Typography>
          </Box>
        )}
      </Container>
    </>
  );
};

export default HomePage;
