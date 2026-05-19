import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  AppBar,
  Box,
  Button,
  Chip,
  Container,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  Divider,
  IconButton,
  Paper,
  Skeleton,
  Snackbar,
  Stack,
  Toolbar,
  Typography,
} from '@mui/material';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import {
  getArticleById,
  publishArticleToWechat,
  updateArticleStatus,
} from '../api/articles';
import PreviewContent from '../components/PreviewContent';
import { useAuth } from '../contexts/AuthContext';

const sourceLabel = (source: string) =>
  source === 'techcrunch' ? 'TechCrunch' : 'The Verge';

const PreviewPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { token } = useAuth();
  const [rejectOpen, setRejectOpen] = useState(false);
  const [snackbar, setSnackbar] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'error' | 'info';
  }>({ open: false, message: '', severity: 'success' });

  const {
    data: article,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['article', id],
    queryFn: () => getArticleById(Number(id)),
    enabled: Boolean(id),
  });

  const publishMutation = useMutation({
    mutationFn: () => publishArticleToWechat(Number(id), token!),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['articles'] });
      setSnackbar({
        open: true,
        message: data.message,
        severity: data.draft_only ? 'info' : 'success',
      });
      setTimeout(() => navigate('/home'), 1500);
    },
    onError: (err: Error) => {
      setSnackbar({ open: true, message: err.message, severity: 'error' });
    },
  });

  const rejectMutation = useMutation({
    mutationFn: () => updateArticleStatus(Number(id), 'rejected', token!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['articles'] });
      setRejectOpen(false);
      setSnackbar({ open: true, message: '已标记为拒绝', severity: 'info' });
      navigate('/home');
    },
    onError: (err: Error) => {
      setSnackbar({ open: true, message: err.message, severity: 'error' });
    },
  });

  const publishedDate = article
    ? new Date(article.published_at).toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
      })
    : '';

  const canOperate =
    article &&
    (article.status === 'processed' || article.status === 'pending_review');

  const wechatTitle = article?.wechat_title ?? article?.title ?? '';
  const titleDiffers =
    Boolean(article) && article!.title !== article!.wechat_title;

  return (
    <>
      <AppBar position="sticky" color="default" elevation={1}>
        <Toolbar>
          <IconButton
            edge="start"
            onClick={() => navigate(-1)}
            aria-label="返回"
            sx={{ minWidth: 44, minHeight: 44 }}
          >
            <ArrowBackIcon />
          </IconButton>
          <Typography
            variant="h6"
            component="h1"
            noWrap
            sx={{ flexGrow: 1, textAlign: 'center', mx: 1 }}
          >
            {isLoading ? '加载中...' : wechatTitle || '文章预览'}
          </Typography>
          <Box sx={{ width: 44 }} />
        </Toolbar>
        {canOperate && (
          <Toolbar variant="dense" sx={{ gap: 1, justifyContent: 'center', pb: 1 }}>
            <Button
              variant="contained"
              color="primary"
              disabled={publishMutation.isPending}
              onClick={() => publishMutation.mutate()}
            >
              {publishMutation.isPending ? '发布中...' : '发布到公众号'}
            </Button>
            <Button
              variant="outlined"
              color="inherit"
              disabled={rejectMutation.isPending}
              onClick={() => setRejectOpen(true)}
            >
              拒绝
            </Button>
          </Toolbar>
        )}
      </AppBar>

      <Container maxWidth="md" sx={{ py: 3 }}>
        {isLoading && (
          <Paper elevation={0} sx={{ p: { xs: 2, md: 4 } }}>
            <Skeleton variant="text" height={48} width="80%" />
            <Skeleton variant="text" height={24} width="40%" sx={{ mt: 2 }} />
            <Skeleton variant="rectangular" height={200} sx={{ mt: 3 }} />
            <Skeleton variant="rectangular" height={200} sx={{ mt: 2 }} />
          </Paper>
        )}

        {error && (
          <Box display="flex" justifyContent="center" py={8}>
            <Typography color="error">
              加载文章失败：{error instanceof Error ? error.message : '未知错误'}
            </Typography>
          </Box>
        )}

        {article && !isLoading && (
          <Paper elevation={0} sx={{ p: { xs: 2, md: 4 }, backgroundColor: '#fff' }}>
            {article.wechat_article_url && (
              <Alert severity="success" sx={{ mb: 2 }}>
                已发布：
                <a href={article.wechat_article_url} target="_blank" rel="noreferrer">
                  {article.wechat_article_url}
                </a>
              </Alert>
            )}

            {titleDiffers && (
              <Alert severity="info" sx={{ mb: 2 }}>
                微信公众号标题有字数/字节限制，发表时将使用下方压缩标题；完整标题：{article.title}
              </Alert>
            )}

            <Typography variant="h4" component="h2" gutterBottom sx={{ fontWeight: 600 }}>
              {wechatTitle}
            </Typography>

            <Stack direction="row" spacing={1} sx={{ mb: 2, flexWrap: 'wrap' }}>
              <Chip label={sourceLabel(article.source)} size="small" variant="outlined" />
              <Chip label={publishedDate} size="small" variant="outlined" />
              <Chip label={article.status} size="small" color="primary" variant="outlined" />
            </Stack>

            {article.image_url && (
              <Box
                component="img"
                src={article.image_url}
                alt={wechatTitle}
                referrerPolicy="no-referrer"
                sx={{
                  width: '100%',
                  maxHeight: 360,
                  objectFit: 'cover',
                  borderRadius: 1,
                  mb: 3,
                }}
              />
            )}

            <Divider sx={{ mb: 3 }} />

            <PreviewContent previewHtml={article.preview_html} />
          </Paper>
        )}
      </Container>

      <Dialog open={rejectOpen} onClose={() => setRejectOpen(false)}>
        <DialogTitle>确认拒绝</DialogTitle>
        <DialogContent>
          <DialogContentText>拒绝后文章将不会发布到公众号，是否继续？</DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRejectOpen(false)}>取消</Button>
          <Button
            color="error"
            onClick={() => rejectMutation.mutate()}
            disabled={rejectMutation.isPending}
          >
            确认拒绝
          </Button>
        </DialogActions>
      </Dialog>

      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={() => setSnackbar((s) => ({ ...s, open: false }))}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity={snackbar.severity}
          onClose={() => setSnackbar((s) => ({ ...s, open: false }))}
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </>
  );
};

export default PreviewPage;
