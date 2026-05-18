export interface LoginResponse {
  token: string
  expires_in: number
}

export async function loginAPI(password: string): Promise<LoginResponse> {
  const response = await fetch('/api/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ password }),
  })

  if (!response.ok) {
    if (response.status === 401) {
      const data = await response.json()
      throw new Error(data.detail || '密码错误')
    }
    throw new Error('登录失败，请稍后重试')
  }

  return response.json()
}
