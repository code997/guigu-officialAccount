import React from 'react';
import { Box } from '@mui/material';
import ReactMarkdown from 'react-markdown';

interface PreviewContentProps {
  /** Markdown 正文（与 previewHtml 二选一） */
  content?: string;
  /** 与公众号草稿一致的 HTML（含转载声明） */
  previewHtml?: string;
}

const wechatStyles = {
  fontSize: { xs: '16px', md: '18px' },
  lineHeight: 1.8,
  color: '#3a3a3a',
  backgroundColor: '#fff',
  '& h1': {
    fontSize: { xs: '24px', md: '28px' },
    fontWeight: 600,
    marginBottom: 2,
  },
  '& h2': {
    fontSize: { xs: '20px', md: '24px' },
    fontWeight: 600,
    marginBottom: 1.5,
  },
  '& p': {
    marginBottom: 2,
  },
  '& img': {
    width: '100%',
    height: 'auto',
    marginY: 2,
    display: 'block',
  },
  '& code': {
    backgroundColor: '#f5f5f5',
    padding: '2px 6px',
    borderRadius: 1,
    fontFamily: 'monospace',
  },
  '& pre': {
    backgroundColor: '#f5f5f5',
    padding: 2,
    borderRadius: 1,
    overflow: 'auto',
  },
  '& hr': {
    margin: '24px 0',
    border: 'none',
    borderTop: '1px solid #eee',
  },
  '& a': {
    color: '#1976d2',
    wordBreak: 'break-all',
  },
};

const PreviewContent: React.FC<PreviewContentProps> = ({ content, previewHtml }) => {
  if (previewHtml) {
    return (
      <Box sx={wechatStyles} dangerouslySetInnerHTML={{ __html: previewHtml }} />
    );
  }

  return (
    <Box sx={wechatStyles}>
      <ReactMarkdown>{content ?? ''}</ReactMarkdown>
    </Box>
  );
};

export default PreviewContent;
