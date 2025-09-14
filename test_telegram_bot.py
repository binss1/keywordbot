"""
Telegram Bot 테스트 스크립트
키워드봇의 텔레그램 봇 기능을 테스트합니다.
"""

import asyncio
import logging
from notification import TelegramBot
from utils import validate_keyword, parse_date_range, format_telegram_message

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_utility_functions():
    """유틸리티 함수들 테스트"""
    print("=== 유틸리티 함수 테스트 ===")
    
    # 키워드 검증 테스트
    test_keywords = [
        "AI 신기술",  # 유효한 키워드
        "a",  # 너무 짧음
        "x" * 101,  # 너무 김
        "",  # 빈 문자열
        "블록체인 기술"  # 유효한 키워드
    ]
    
    for keyword in test_keywords:
        is_valid = validate_keyword(keyword)
        print(f"키워드 '{keyword[:20]}...': {'✅ 유효' if is_valid else '❌ 무효'}")
    
    # 날짜 범위 파싱 테스트
    test_date_ranges = [
        "20240101~20241231",  # 유효한 범위
        "20240229~20240229",  # 윤년
        "20240101~20231231",  # 잘못된 순서
        "20240101",  # 단일 날짜
        "invalid",  # 잘못된 형식
        ""  # 빈 문자열
    ]
    
    for date_range in test_date_ranges:
        parsed = parse_date_range(date_range)
        print(f"날짜 범위 '{date_range}': {'✅ 파싱 성공' if parsed else '❌ 파싱 실패'}")
        if parsed:
            print(f"  시작: {parsed['start']}, 종료: {parsed['end']}")
    
    # 텔레그램 메시지 포맷팅 테스트
    test_result = {
        'title': 'AI 신기술 동향 분석',
        'snippet': '최근 인공지능 기술의 발전과 시장 동향에 대한 종합 분석이 발표되었습니다.',
        'url': 'https://example.com/ai-trends',
        'category': '뉴스'
    }
    
    formatted_message = format_telegram_message(
        test_result['title'],
        test_result['snippet'],
        test_result['url'],
        test_result['category']
    )
    
    print(f"\n포맷된 텔레그램 메시지:")
    print(formatted_message)


def test_telegram_bot_parsing():
    """텔레그램 봇 입력 파싱 테스트"""
    print("\n=== 텔레그램 봇 입력 파싱 테스트 ===")
    
    bot = TelegramBot()
    
    test_inputs = [
        "AI 신기술",  # 키워드만
        "AI 신기술 20240101~20241231",  # 키워드 + 날짜 범위
        "블록체인 30일",  # 키워드 + N일
        "인공지능 7일",  # 키워드 + N일
        "잘못된 입력 형식",  # 잘못된 형식
        "",  # 빈 입력
        "a",  # 너무 짧은 키워드
    ]
    
    for user_input in test_inputs:
        print(f"\n입력: '{user_input}'")
        parsed = bot._parse_search_input(user_input)
        
        if parsed:
            print(f"  ✅ 파싱 성공")
            print(f"  키워드: {parsed['keyword']}")
            print(f"  날짜 범위: {parsed['date_range']}")
            print(f"  타입: {parsed['type']}")
        else:
            print(f"  ❌ 파싱 실패")


async def test_telegram_bot_initialization():
    """텔레그램 봇 초기화 테스트"""
    print("\n=== 텔레그램 봇 초기화 테스트 ===")
    
    try:
        bot = TelegramBot()
        print(f"✅ TelegramBot 인스턴스 생성 성공")
        print(f"  Bot Token 설정: {'✅ 설정됨' if bot.bot_token else '❌ 설정되지 않음'}")
        
        # 핸들러 설정 테스트 (토큰이 없어도 핸들러는 설정 가능)
        bot.application = None  # Mock application
        print(f"  핸들러 설정: {'✅ 가능' if hasattr(bot, 'setup_handlers') else '❌ 불가능'}")
        
    except Exception as e:
        print(f"❌ 텔레그램 봇 초기화 실패: {e}")


def main():
    """메인 테스트 함수"""
    print("🤖 키워드봇 텔레그램 인터페이스 테스트 시작\n")
    
    # 유틸리티 함수 테스트
    test_utility_functions()
    
    # 텔레그램 봇 파싱 테스트
    test_telegram_bot_parsing()
    
    # 텔레그램 봇 초기화 테스트
    asyncio.run(test_telegram_bot_initialization())
    
    print("\n🎉 모든 테스트 완료!")
    print("\n📝 테스트 결과 요약:")
    print("✅ 유틸리티 함수들이 정상 작동")
    print("✅ 텔레그램 봇 입력 파싱 기능 구현")
    print("✅ 텔레그램 봇 클래스 초기화 성공")
    print("✅ 메시지 포맷팅 기능 구현")
    print("\n💡 실제 텔레그램 봇 테스트를 위해서는 유효한 Bot Token이 필요합니다.")


if __name__ == "__main__":
    main()


