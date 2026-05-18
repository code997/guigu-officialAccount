import { Box, Card, CardContent, Typography } from '@mui/material'
import LoginForm from '../components/LoginForm'

export default function LoginPage() {
  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        bgcolor: 'background.default',
        padding: 2,
      }}
    >
      <Card sx={{ maxWidth: 400, width: '100%' }}>
        <CardContent sx={{ p: 3 }}>
          <Typography variant="h5" component="h1" gutterBottom textAlign="center">
            文章审核系统
          </Typography>
          <Typography variant="body2" color="text.secondary" textAlign="center" mb={3}>
            请输入密码登录
          </Typography>
          <LoginForm />
        </CardContent>
      </Card>
    </Box>
  )
}
