import logging
import requests
from typing import Optional

logger = logging.getLogger(__name__)


class ImageHandler:
    """处理文章图片（简化版）"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (compatible; NewsBot/1.0)'
        })

    def validate_image_url(self, image_url: Optional[str]) -> bool:
        """验证图片URL是否可访问"""
        if not image_url:
            return False

        try:
            response = self.session.head(image_url, timeout=5)
            if response.status_code == 200:
                content_type = response.headers.get('Content-Type', '')
                if 'image' in content_type:
                    logger.info(f"Image URL validated: {image_url}")
                    return True

            logger.warning(f"Image URL invalid: {image_url}, status: {response.status_code}")
            return False

        except Exception as e:
            logger.error(f"Image validation failed: {e}")
            return False

    def download_image(self, image_url: str) -> Optional[bytes]:
        """下载图片（Phase 2简化版，Phase 4集成微信素材库）"""
        try:
            response = self.session.get(image_url, timeout=10)
            if response.status_code == 200:
                logger.info(f"Image downloaded: {len(response.content)} bytes")
                return response.content
            return None

        except Exception as e:
            logger.error(f"Image download failed: {e}")
            return None


# Phase 4将扩展：上传到微信素材库
# def upload_to_wechat(image_data: bytes) -> str:
#     """上传图片到微信公众号素材库"""
#     pass
