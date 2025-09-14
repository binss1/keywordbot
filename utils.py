"""
Utility functions for Keyword Bot Project
키워드봇 프로젝트의 유틸리티 함수들
"""

import logging
import hashlib
import re
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, urljoin
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def generate_url_hash(url: str) -> str:
    """
    Generate a hash for URL to use as unique identifier
    
    Args:
        url (str): URL to hash
        
    Returns:
        str: MD5 hash of the URL
    """
    return hashlib.md5(url.encode('utf-8')).hexdigest()


def clean_text(text: str, max_length: int = 200) -> str:
    """
    Clean and truncate text content
    
    Args:
        text (str): Text to clean
        max_length (int): Maximum length of cleaned text
        
    Returns:
        str: Cleaned and truncated text
    """
    if not text:
        return ""
    
    # Remove extra whitespace and newlines
    cleaned = re.sub(r'\s+', ' ', text.strip())
    
    # Truncate if too long
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length-3] + "..."
    
    return cleaned


def extract_domain(url: str) -> str:
    """
    Extract domain from URL
    
    Args:
        url (str): URL to extract domain from
        
    Returns:
        str: Domain name
    """
    try:
        parsed = urlparse(url)
        return parsed.netloc
    except Exception as e:
        logger.error(f"Error extracting domain from URL {url}: {e}")
        return ""


def categorize_by_domain(url: str) -> str:
    """
    Categorize content by domain
    
    Args:
        url (str): URL to categorize
        
    Returns:
        str: Category based on domain
    """
    domain = extract_domain(url).lower()
    
    # News sites
    news_domains = ['news.naver.com', 'news.daum.net', 'news.khan.co.kr', 'news.jtbc.co.kr']
    if any(news_domain in domain for news_domain in news_domains):
        return "뉴스"
    
    # Blog platforms
    blog_domains = ['blog.naver.com', 'blog.daum.net', 'tistory.com', 'brunch.co.kr']
    if any(blog_domain in domain for blog_domain in blog_domains):
        return "블로그"
    
    # Social media
    social_domains = ['twitter.com', 'facebook.com', 'instagram.com', 'linkedin.com']
    if any(social_domain in domain for social_domain in social_domains):
        return "소셜미디어"
    
    # Tech/IT sites
    tech_domains = ['zdnet.co.kr', 'itworld.co.kr', 'techcrunch.com', 'theverge.com']
    if any(tech_domain in domain for tech_domain in tech_domains):
        return "기술"
    
    return "기타"


def format_telegram_message(title: str, snippet: str, url: str, category: str = "기타") -> str:
    """
    Format message for Telegram notification
    
    Args:
        title (str): Article title
        snippet (str): Article snippet
        url (str): Article URL
        category (str): Content category
        
    Returns:
        str: Formatted Telegram message
    """
    # Clean and truncate text (snippet 200자로 확장)
    clean_title = clean_text(title, 100)
    clean_snippet = clean_text(snippet, 200)
    
    # 템플릿 변수 바인딩
    message_template = "📌 [{category}] {title}\n{snippet}\n🔗 원문보기 → {url}"
    
    message = message_template.format(
        category=category,
        title=clean_title,
        snippet=clean_snippet,
        url=url
    )
    
    return message


def parse_date_range(date_range: str) -> Optional[Dict[str, datetime]]:
    """
    Parse date range string (YYYYMMDD~YYYYMMDD or N일)
    
    Args:
        date_range (str): Date range string
        
    Returns:
        Optional[Dict[str, datetime]]: Parsed date range or None if invalid
    """
    if not date_range:
        return None
    
    try:
        # N일 형식 처리
        if date_range.endswith('일'):
            days = int(date_range[:-1])
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            return {
                'start': start_date,
                'end': end_date
            }
        
        # YYYYMMDD~YYYYMMDD 형식 처리
        if '~' in date_range:
            start_str, end_str = date_range.split('~', 1)
            start_date = datetime.strptime(start_str.strip(), '%Y%m%d')
            end_date = datetime.strptime(end_str.strip(), '%Y%m%d')
        else:
            # Single date
            start_date = datetime.strptime(date_range.strip(), '%Y%m%d')
            end_date = start_date + timedelta(days=1)
        
        return {
            'start': start_date,
            'end': end_date
        }
    except ValueError as e:
        logger.error(f"Error parsing date range {date_range}: {e}")
        return None


def validate_keyword(keyword: str) -> bool:
    """
    Validate search keyword
    
    Args:
        keyword (str): Keyword to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not keyword or not keyword.strip():
        return False
    
    # Check for minimum length
    if len(keyword.strip()) < 2:
        return False
    
    # Check for maximum length
    if len(keyword.strip()) > 100:
        return False
    
    return True


def sanitize_keyword(keyword: str) -> str:
    """
    Sanitize search keyword for Google Custom Search
    
    Args:
        keyword (str): Keyword to sanitize
        
    Returns:
        str: Sanitized keyword
    """
    # Remove extra whitespace
    sanitized = keyword.strip()
    
    # Add quotes for exact match if not already present
    if not (sanitized.startswith('"') and sanitized.endswith('"')):
        sanitized = f'"{sanitized}"'
    
    return sanitized


def log_function_call(func_name: str, **kwargs):
    """
    Log function call for debugging
    
    Args:
        func_name (str): Name of the function being called
        **kwargs: Function arguments
    """
    logger.debug(f"Calling {func_name} with args: {kwargs}")


def handle_api_error(error: Exception, context: str = "") -> Dict[str, Any]:
    """
    Handle API errors and return standardized error response
    
    Args:
        error (Exception): The error that occurred
        context (str): Additional context about where the error occurred
        
    Returns:
        Dict[str, Any]: Standardized error response
    """
    error_message = f"API error in {context}: {str(error)}" if context else str(error)
    logger.error(error_message)
    
    return {
        'error': True,
        'message': error_message,
        'timestamp': datetime.now().isoformat()
    }


def parse_telegram_command(text: str) -> Dict[str, Any]:
    """
    Parse Telegram command and arguments
    
    Args:
        text (str): Command text from Telegram
        
    Returns:
        Dict[str, Any]: Parsed command information
    """
    if not text:
        return {'command': '', 'args': []}
    
    parts = text.strip().split()
    command = parts[0].lower() if parts else ''
    args = parts[1:] if len(parts) > 1 else []
    
    return {
        'command': command,
        'args': args,
        'full_text': text
    }


def validate_telegram_input(text: str) -> Dict[str, Any]:
    """
    Validate Telegram user input
    
    Args:
        text (str): User input text
        
    Returns:
        Dict[str, Any]: Validation result
    """
    if not text or not text.strip():
        return {
            'valid': False,
            'error': '입력이 비어있습니다.'
        }
    
    # 길이 검사
    if len(text) > 1000:
        return {
            'valid': False,
            'error': '입력이 너무 깁니다. (최대 1000자)'
        }
    
    # 특수 문자 검사 (기본적인 보안)
    dangerous_chars = ['<', '>', '&', '"', "'"]
    if any(char in text for char in dangerous_chars):
        return {
            'valid': False,
            'error': '허용되지 않는 문자가 포함되어 있습니다.'
        }
    
    return {
        'valid': True,
        'error': None
    }


def create_telegram_keyboard(buttons: List[List[str]], callback_data: List[List[str]] = None) -> Dict[str, Any]:
    """
    Create inline keyboard for Telegram
    
    Args:
        buttons (List[List[str]]): Button text matrix
        callback_data (List[List[str]], optional): Callback data matrix
        
    Returns:
        Dict[str, Any]: Keyboard configuration
    """
    keyboard = []
    
    for i, row in enumerate(buttons):
        keyboard_row = []
        for j, button_text in enumerate(row):
            callback = callback_data[i][j] if callback_data and i < len(callback_data) and j < len(callback_data[i]) else button_text.lower().replace(' ', '_')
            keyboard_row.append({
                'text': button_text,
                'callback_data': callback
            })
        keyboard.append(keyboard_row)
    
    return {
        'inline_keyboard': keyboard
    }


def escape_markdown(text: str) -> str:
    """
    Escape special characters for Telegram Markdown
    
    Args:
        text (str): Text to escape
        
    Returns:
        str: Escaped text
    """
    if not text:
        return ""
    
    # Telegram Markdown special characters
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    
    escaped_text = text
    for char in special_chars:
        escaped_text = escaped_text.replace(char, f'\\{char}')
    
    return escaped_text


def format_search_result_for_telegram(result: Dict[str, Any]) -> str:
    """
    Format search result for Telegram message with improved formatting
    
    Args:
        result (Dict[str, Any]): Search result data
        
    Returns:
        str: Formatted message
    """
    # 필수 필드 추출 및 기본값 설정
    title = result.get('title', '제목 없음')
    snippet = result.get('snippet', '내용 없음')
    url = result.get('url', '')
    category = result.get('category', '기타')
    
    # 텍스트 정리 (snippet 200자로 확장)
    clean_title = clean_text(title, 100)
    clean_snippet = clean_text(snippet, 200)
    
    # Markdown 이스케이프 처리
    safe_title = escape_markdown(clean_title)
    safe_snippet = escape_markdown(clean_snippet)
    safe_category = escape_markdown(category)
    
    # 템플릿 기반 메시지 포맷팅
    message_template = "📌 *\\[{category}\\]* {title}\n\n{snippet}\n\n🔗 [원문보기]({url})"
    
    message = message_template.format(
        category=safe_category,
        title=safe_title,
        snippet=safe_snippet,
        url=url
    )
    
    return message
