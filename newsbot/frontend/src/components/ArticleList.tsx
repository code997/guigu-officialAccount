import React from 'react';
import { Grid } from '@mui/material';
import ArticleCard from './ArticleCard';
import { Article } from '../api/articles';

interface ArticleListProps {
  articles: Article[];
}

const ArticleList: React.FC<ArticleListProps> = ({ articles }) => {
  return (
    <Grid container spacing={2}>
      {articles.map((article) => (
        <Grid
          item
          xs={12}      // Mobile: 1 column (full width)
          md={6}       // Tablet: 2 columns
          lg={4}       // Desktop: 3 columns
          key={article.id}
        >
          <ArticleCard article={article} />
        </Grid>
      ))}
    </Grid>
  );
};

export default ArticleList;
