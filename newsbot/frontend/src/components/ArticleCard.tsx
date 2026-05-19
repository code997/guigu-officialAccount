import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card,
  CardMedia,
  CardContent,
  CardActions,
  Typography,
  Chip,
  Stack,
  Button,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import { Article } from '../api/articles';

interface ArticleCardProps {
  article: Article;
}

const ArticleCard: React.FC<ArticleCardProps> = ({ article }) => {
  const navigate = useNavigate();
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));

  // Truncate summary based on device
  const summaryLength = isMobile ? 100 : 200;
  const truncatedSummary =
    article.summary.length > summaryLength
      ? `${article.summary.substring(0, summaryLength)}...`
      : article.summary;

  // Format published date
  const publishedDate = new Date(article.published_at).toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });

  // Map status to Chinese
  const statusMap: Record<string, string> = {
    scraped: '已抓取',
    processed: '待审核',
    pending_review: '待审核',
    published: '已发布',
    rejected: '已拒绝',
  };

  return (
    <Card
      sx={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        '&:hover': {
          boxShadow: 6,
          transition: 'box-shadow 0.3s',
        },
      }}
    >
      {article.image_url && (
        <CardMedia
          component="img"
          height="160"
          image={article.image_url}
          alt={article.title}
          sx={{ objectFit: 'cover' }}
          referrerPolicy="no-referrer"
        />
      )}

      <CardContent sx={{ flexGrow: 1 }}>
        {/* Title - single line with ellipsis */}
        <Typography
          variant="h6"
          component="h2"
          gutterBottom
          noWrap
          sx={{ fontWeight: 600 }}
        >
          {article.title}
        </Typography>

        {/* Summary */}
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 2, minHeight: '3em' }}
        >
          {truncatedSummary}
        </Typography>

        {/* Source and Date - inline */}
        <Stack direction="row" spacing={1} sx={{ mb: 1, flexWrap: 'wrap' }}>
          <Typography variant="caption" color="text.secondary">
            {article.source === 'techcrunch' ? 'TechCrunch' : 'The Verge'}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            •
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {publishedDate}
          </Typography>
        </Stack>

        {/* Status and Recommendation Badges */}
        <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
          <Chip
            label={statusMap[article.status] || article.status}
            size="small"
            color={article.status === 'published' ? 'success' : 'default'}
          />
          {article.is_recommended && (
            <Chip label="推荐" size="small" color="warning" />
          )}
        </Stack>
      </CardContent>

      <CardActions sx={{ p: 2, pt: 0 }}>
        <Button
          size={isMobile ? 'large' : 'medium'}
          variant="outlined"
          fullWidth
          onClick={() => navigate(`/articles/${article.id}`)}
          sx={{
            minHeight: isMobile ? 44 : 36, // Touch-friendly on mobile
          }}
        >
          预览
        </Button>
      </CardActions>
    </Card>
  );
};

export default ArticleCard;
