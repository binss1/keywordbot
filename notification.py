"""
Telegram Bot interface for Keyword Bot Project
키워드봇 프로젝트의 텔레그램 봇 인터페이스
"""

import logging
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, 
    filters, ContextTypes, CallbackQueryHandler
)
from telegram.error import TelegramError

from config import Config
from utils import (
    validate_keyword, sanitize_keyword, parse_date_range,
    format_telegram_message, format_search_result_for_telegram, 
    clean_text, categorize_by_domain
)
from search import search_keyword
from data_processing import process_search_results, clean_search_results
from notification_service import get_notification_service

logger = logging.getLogger(__name__)


class TelegramBot:
    """Telegram Bot 클래스 - 사용자 인터페이스 관리"""
    
    def __init__(self):
        """Telegram Bot 초기화"""
        self.config = Config.get_telegram_config()
        self.application = None
        self.bot_token = self.config.get('bot_token', '')
        
        if not self.bot_token:
            logger.warning("Telegram Bot token not configured")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        /start 명령어 핸들러
        
        Args:
            update: Telegram update object
            context: Bot context
        """
        user = update.effective_user
        welcome_message = f"""
🤖 **키워드봇에 오신 것을 환영합니다!**

안녕하세요, {user.first_name}님! 
저는 키워드 기반 정보 수집·요약·알림 서비스입니다.

**사용 방법:**
1. `/search` 명령어로 검색 시작
2. 키워드 입력 (예: "AI 신기술")
3. 기간 조건 입력 (선택사항, 예: 20240101~20241231)

**주요 기능:**
• 🔍 키워드 기반 자동 검색
• 📝 결과 요약 및 중복 필터링  
• 📱 실시간 텔레그램 알림

지금 `/search` 명령어로 시작해보세요!
        """
        
        keyboard = [
            [InlineKeyboardButton("🔍 검색 시작", callback_data="start_search")],
            [InlineKeyboardButton("ℹ️ 도움말", callback_data="help")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            welcome_message,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
        
        logger.info(f"User {user.id} started the bot")
    
    async def search_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        /search 명령어 핸들러
        
        Args:
            update: Telegram update object
            context: Bot context
        """
        search_instructions = """
🔍 **키워드 검색**

검색할 키워드를 입력해주세요.

**입력 형식:**
• 키워드만: `AI 신기술`
• 키워드 + 기간: `AI 신기술 20240101~20241231`
• 키워드 + 최근 N일: `AI 신기술 7일`

**예시:**
• `인공지능`
• `블록체인 20240101~20240331`
• `스타트업 30일`

키워드를 입력해주세요:
        """
        
        # 사용자 상태를 'waiting_keyword'로 설정
        context.user_data['state'] = 'waiting_keyword'
        
        await update.message.reply_text(
            search_instructions,
            parse_mode='Markdown'
        )
        
        logger.info(f"User {update.effective_user.id} started search")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        /help 명령어 핸들러
        
        Args:
            update: Telegram update object
            context: Bot context
        """
        help_message = """
ℹ️ **키워드봇 도움말**

**명령어:**
• `/start` - 봇 시작 및 환영 메시지
• `/search` - 키워드 검색 시작
• `/help` - 이 도움말 표시

**검색 방법:**
1. `/search` 명령어 입력
2. 키워드 입력 (필수)
3. 기간 조건 입력 (선택사항)

**기간 형식:**
• `YYYYMMDD~YYYYMMDD` - 특정 기간
• `N일` - 최근 N일
• 생략 시 - 최근 7일

**예시:**
• `인공지능`
• `블록체인 20240101~20240331`
• `스타트업 30일`

**지원 사이트:**
• 뉴스 (네이버, 다음, JTBC 등)
• 블로그 (네이버, 티스토리 등)
• 기술 사이트 (ZDNet, ITWorld 등)

문제가 있으시면 언제든 문의해주세요!
        """
        
        await update.message.reply_text(
            help_message,
            parse_mode='Markdown'
        )
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        일반 메시지 핸들러
        
        Args:
            update: Telegram update object
            context: Bot context
        """
        user_data = context.user_data
        user_state = user_data.get('state', '')
        
        if user_state == 'waiting_keyword':
            await self._process_search_input(update, context)
        else:
            # 기본 응답
            await update.message.reply_text(
                "안녕하세요! `/start` 명령어로 시작하거나 `/help`로 도움말을 확인해주세요.",
                parse_mode='Markdown'
            )
    
    async def _process_search_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        검색 입력 처리
        
        Args:
            update: Telegram update object
            context: Bot context
        """
        user_input = update.message.text.strip()
        user_data = context.user_data
        
        try:
            # 입력 파싱
            parsed_input = self._parse_search_input(user_input)
            
            if not parsed_input:
                await update.message.reply_text(
                    "❌ 잘못된 입력 형식입니다.\n\n"
                    "올바른 형식:\n"
                    "• `키워드`\n"
                    "• `키워드 YYYYMMDD~YYYYMMDD`\n"
                    "• `키워드 N일`\n\n"
                    "다시 입력해주세요:",
                    parse_mode='Markdown'
                )
                return
            
            keyword = parsed_input['keyword']
            date_range = parsed_input.get('date_range', '')
            
            # 키워드 유효성 검사
            if not validate_keyword(keyword):
                await update.message.reply_text(
                    "❌ 키워드가 올바르지 않습니다.\n"
                    "• 2자 이상 100자 이하로 입력해주세요\n"
                    "• 다시 입력해주세요:",
                    parse_mode='Markdown'
                )
                return
            
            # 검색 요청 처리
            await self._handle_search_request(update, context, keyword, date_range)
            
        except Exception as e:
            logger.error(f"Error processing search input: {e}")
            await update.message.reply_text(
                "❌ 검색 처리 중 오류가 발생했습니다.\n"
                "다시 시도해주세요.",
                parse_mode='Markdown'
            )
        finally:
            # 상태 초기화
            user_data['state'] = ''
    
    def _parse_search_input(self, user_input: str) -> Optional[Dict[str, Any]]:
        """
        사용자 입력 파싱
        
        Args:
            user_input: 사용자 입력 문자열
            
        Returns:
            Optional[Dict[str, Any]]: 파싱된 입력 또는 None
        """
        import re
        
        # 날짜 범위 패턴 (YYYYMMDD~YYYYMMDD)
        date_range_pattern = r'(\d{8})~(\d{8})'
        # N일 패턴
        days_pattern = r'(\d+)일'
        
        # 날짜 범위 검사
        date_match = re.search(date_range_pattern, user_input)
        if date_match:
            start_date, end_date = date_match.groups()
            keyword = user_input.replace(date_match.group(), '').strip()
            return {
                'keyword': keyword,
                'date_range': f"{start_date}~{end_date}",
                'type': 'date_range'
            }
        
        # N일 검사
        days_match = re.search(days_pattern, user_input)
        if days_match:
            days = days_match.group(1)
            keyword = user_input.replace(days_match.group(), '').strip()
            return {
                'keyword': keyword,
                'date_range': f"{days}일",
                'type': 'days'
            }
        
        # 키워드만 있는 경우
        if user_input and len(user_input.strip()) >= 2:
            return {
                'keyword': user_input.strip(),
                'date_range': '',
                'type': 'keyword_only'
            }
        
        return None
    
    async def _handle_search_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE, 
                                   keyword: str, date_range: str) -> None:
        """
        검색 요청 처리
        
        Args:
            update: Telegram update object
            context: Bot context
            keyword: 검색 키워드
            date_range: 날짜 범위
        """
        # 검색 시작 메시지
        search_message = f"""
🔍 **검색 시작**

**키워드:** {keyword}
**기간:** {date_range if date_range else '최근 7일'}

검색을 진행하고 있습니다...
        """
        
        await update.message.reply_text(
            search_message,
            parse_mode='Markdown'
        )
        
        try:
            # 실제 검색 실행
            search_result = search_keyword(keyword, date_range)
            
            if search_result.get('success'):
                # 검색 결과 정리 및 중복 제거
                raw_results = search_result.get('results', [])
                cleaned_results = clean_search_results(raw_results)
                
                # 중복 URL 필터링 및 Airtable 저장
                processed_result = process_search_results(
                    cleaned_results, 
                    keyword, 
                    date_range, 
                    save_to_airtable=True
                )
                
                new_results = processed_result.get('new_results', [])
                duplicate_results = processed_result.get('duplicate_results', [])
                total_results = search_result.get('total_results', 0)
                saved_count = processed_result.get('saved_count', 0)
                
                if len(new_results) > 0:
                    # 개선된 알림 서비스 사용
                    notification_service = get_notification_service()
                    chat_id = str(update.effective_chat.id)
                    
                    # 검색 결과 알림 전송
                    send_result = await notification_service.send_search_results(
                        chat_id=chat_id,
                        search_results=new_results,
                        keyword=keyword,
                        date_range=date_range
                    )
                    
                    # 전송 결과 로깅
                    if send_result.get('success'):
                        logger.info(f"Search results sent successfully: {send_result.get('sent_count', 0)} messages")
                        logger.info(f"Total time: {send_result.get('total_time', 0):.2f}s")
                        logger.info(f"Meets 5min target: {send_result.get('meets_5min_target', False)}")
                    else:
                        logger.error(f"Failed to send search results: {send_result.get('error', 'Unknown error')}")
                        
                        # 폴백으로 기본 메시지 전송
                        fallback_message = f"""
✅ **검색 완료**

**키워드:** {keyword}
**기간:** {date_range if date_range else '최근 7일'}
**신규 정보:** {len(new_results)}건

알림 전송에 문제가 발생했습니다. 잠시 후 다시 시도해주세요.
                        """
                        
                        await update.message.reply_text(
                            fallback_message,
                            parse_mode='Markdown'
                        )
                
                else:
                    # 신규 결과가 없는 경우
                    if len(duplicate_results) > 0:
                        no_new_results_message = f"""
📋 **신규 정보 없음**

**키워드:** {keyword}
**기간:** {date_range if date_range else '최근 7일'}
**전체 결과:** {total_results}건
**중복 제거:** {len(duplicate_results)}건

모든 검색 결과가 이미 저장된 정보입니다.
새로운 정보가 나오면 알려드리겠습니다!
                        """
                        
                        await update.message.reply_text(
                            no_new_results_message,
                            parse_mode='Markdown'
                        )
                    else:
                        # 완전히 결과가 없는 경우
                        no_results_message = f"""
❌ **검색 결과 없음**

**키워드:** {keyword}
**기간:** {date_range if date_range else '최근 7일'}

해당 조건으로 검색된 결과가 없습니다.
다른 키워드나 기간으로 다시 시도해보세요.
                        """
                        
                        await update.message.reply_text(
                            no_results_message,
                            parse_mode='Markdown'
                        )
            
            else:
                # 검색 실패
                error_message = f"""
❌ **검색 실패**

**키워드:** {keyword}
**오류:** {search_result.get('message', '알 수 없는 오류')}

잠시 후 다시 시도해주세요.
                """
                
                await update.message.reply_text(
                    error_message,
                    parse_mode='Markdown'
                )
        
        except Exception as e:
            logger.error(f"Error in search request handling: {e}")
            
            error_message = f"""
❌ **검색 중 오류 발생**

**키워드:** {keyword}
**오류:** 시스템 오류가 발생했습니다.

잠시 후 다시 시도해주세요.
            """
            
            await update.message.reply_text(
                error_message,
                parse_mode='Markdown'
            )
        
        logger.info(f"Search completed for keyword: {keyword}, date_range: {date_range}")
    
    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        인라인 키보드 콜백 처리
        
        Args:
            update: Telegram update object
            context: Bot context
        """
        query = update.callback_query
        await query.answer()
        
        if query.data == "start_search":
            await self.search_command(update, context)
        elif query.data == "help":
            await self.help_command(update, context)
    
    async def send_notification(self, chat_id: str, message: str) -> bool:
        """
        알림 메시지 전송
        
        Args:
            chat_id: 채팅 ID
            message: 전송할 메시지
            
        Returns:
            bool: 전송 성공 여부
        """
        try:
            if not self.application:
                logger.error("Bot application not initialized")
                return False
            
            await self.application.bot.send_message(
                chat_id=chat_id,
                text=message,
                parse_mode='Markdown'
            )
            
            logger.info(f"Notification sent to chat {chat_id}")
            return True
            
        except TelegramError as e:
            logger.error(f"Failed to send notification to {chat_id}: {e}")
            return False
    
    def setup_handlers(self) -> None:
        """봇 핸들러 설정"""
        if not self.application:
            logger.error("Bot application not initialized")
            return
        
        # 명령어 핸들러
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("search", self.search_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        
        # 메시지 핸들러
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # 콜백 쿼리 핸들러
        self.application.add_handler(CallbackQueryHandler(self.handle_callback_query))
        
        logger.info("Telegram bot handlers setup completed")
    
    async def start_bot(self) -> None:
        """봇 시작"""
        if not self.bot_token:
            logger.error("Bot token not configured")
            return
        
        try:
            # Application 생성
            self.application = Application.builder().token(self.bot_token).build()
            
            # 핸들러 설정
            self.setup_handlers()
            
            # 봇 시작
            await self.application.initialize()
            await self.application.start()
            await self.application.updater.start_polling()
            
            logger.info("Telegram bot started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start Telegram bot: {e}")
            raise
    
    async def stop_bot(self) -> None:
        """봇 중지"""
        if self.application:
            await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()
            logger.info("Telegram bot stopped")


# 전역 봇 인스턴스
telegram_bot = TelegramBot()


async def start_telegram_bot():
    """텔레그램 봇 시작 함수"""
    await telegram_bot.start_bot()


async def stop_telegram_bot():
    """텔레그램 봇 중지 함수"""
    await telegram_bot.stop_bot()


def send_telegram_notification(chat_id: str, message: str) -> bool:
    """
    텔레그램 알림 전송 (동기 함수)
    
    Args:
        chat_id: 채팅 ID
        message: 전송할 메시지
        
    Returns:
        bool: 전송 성공 여부
    """
    try:
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(telegram_bot.send_notification(chat_id, message))
    except Exception as e:
        logger.error(f"Failed to send notification: {e}")
        return False


if __name__ == "__main__":
    # 봇 테스트 실행
    async def main():
        await start_telegram_bot()
        try:
            # 봇이 계속 실행되도록 대기
            await asyncio.Event().wait()
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        finally:
            await stop_telegram_bot()
    
    asyncio.run(main())

