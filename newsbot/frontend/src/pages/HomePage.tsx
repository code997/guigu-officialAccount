import { Box, Typography, Button } from '@mui/material'
import { useAuth } from '../contexts/AuthContext'

export default function HomePage() {
  const { logout } = useAuth()

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        欢迎来到文章审核系统
      </Typography>
      <Typography variant="body1" paragraph>
        您已成功登录。
      </Typography>
      <Button variant="outlined" onClick={logout}>
        退出登录
      </Button>
    </Box>
  )
}
