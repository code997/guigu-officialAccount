import React from 'react';
import { Container, CircularProgress, Box, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import NavigationBar from '../components/NavigationBar';
import ArticleList from '../components/ArticleList';
import { getArticles } from '../api/articles';

const HomePage: React.FC = () => {
  const {
    data: articles,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['articles', 'processed'],
    queryFn: () => getArticles('processed'),
  });

  return (
    <>
      <NavigationBar />
      <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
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
              暂无待审核文章
            </Typography>
          </Box>
        )}
      </Container>
    </>
  );
};

export default HomePage;
