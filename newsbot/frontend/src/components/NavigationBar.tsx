import React from 'react';
import {
  AppBar,
  Toolbar,
  Typography,
  Button,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import { useAuth } from '../contexts/AuthContext';

const NavigationBar: React.FC = () => {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const { logout } = useAuth();

  return (
    <AppBar position="sticky">
      <Toolbar>
        <Typography
          variant={isMobile ? 'h6' : 'h5'}
          component="h1"
          sx={{ flexGrow: 1, fontWeight: 600 }}
        >
          文章审核系统
        </Typography>
        <Button color="inherit" onClick={logout}>
          退出登录
        </Button>
      </Toolbar>
    </AppBar>
  );
};

export default NavigationBar;
