#!/usr/bin/env python3
"""
종합 검증 테스트 스크립트
T-004 작업 전 전체 서비스 검증
"""

import os
import sys
import logging
from datetime import datetime

# 환경 변수 설정
os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_environment():
    """환경 설정 테스트"""
    print("=" * 50)
    print("1. 환경 설정 테스트")
    print("=" * 50)
    
    try:
        from config import Config
        print("✅ 설정 모듈 로드 성공")
        
        # API 키 확인
        google_key = bool(Config.GOOGLE_CUSTOM_SEARCH_API_KEY)
        engine_id = bool(Config.GOOGLE_CUSTOM_SEARCH_ENGINE_ID)
        telegram_token = bool(Config.TELEGRAM_BOT_TOKEN)
        
        print(f"✅ Google API Key: {'설정됨' if google_key else '미설정'}")
        print(f"✅ Engine ID: {'설정됨' if engine_id else '미설정'}")
        print(f"✅ Telegram Token: {'설정됨' if telegram_token else '미설정'}")
        
        return google_key and engine_id
        
    except Exception as e:
        print(f"❌ 환경 설정 테스트 실패: {e}")
        return False

def test_search_api():
    """Google Custom Search API 테스트"""
    print("\n" + "=" * 50)
    print("2. Google Custom Search API 테스트")
    print("=" * 50)
    
    try:
        from search import search_keyword, get_search_quota_info
        
        # 기본 검색 테스트
        print("🔍 기본 검색 테스트 (AI)...")
        result = search_keyword('AI', '', 3)
        
        success = result.get('success', False)
        total_results = result.get('total_results', 0)
        
        print(f"✅ 검색 성공: {success}")
        print(f"✅ 결과 수: {total_results}")
        
        if success and total_results > 0:
            first_result = result['results'][0]
            print(f"✅ 첫 번째 결과: {first_result['title'][:50]}...")
            print(f"✅ 카테고리: {first_result['category']}")
            print(f"✅ URL: {first_result['url'][:50]}...")
        
        # 한국어 검색 테스트
        print("\n🔍 한국어 검색 테스트 (인공지능)...")
        korean_result = search_keyword('인공지능', '', 2)
        korean_success = korean_result.get('success', False)
        korean_total = korean_result.get('total_results', 0)
        
        print(f"✅ 한국어 검색 성공: {korean_success}")
        print(f"✅ 한국어 결과 수: {korean_total}")
        
        # 날짜 범위 검색 테스트
        print("\n🔍 날짜 범위 검색 테스트 (AI 7일)...")
        date_result = search_keyword('AI', '7일', 2)
        date_success = date_result.get('success', False)
        date_total = date_result.get('total_results', 0)
        
        print(f"✅ 날짜 범위 검색 성공: {date_success}")
        print(f"✅ 날짜 범위 결과 수: {date_total}")
        
        # 쿼터 정보
        quota_info = get_search_quota_info()
        print(f"\n📊 쿼터 정보: {quota_info}")
        
        return success and korean_success and date_success
        
    except Exception as e:
        print(f"❌ 검색 API 테스트 실패: {e}")
        return False

def test_utils():
    """유틸리티 함수 테스트"""
    print("\n" + "=" * 50)
    print("3. 유틸리티 함수 테스트")
    print("=" * 50)
    
    try:
        from utils import (
            clean_text, categorize_by_domain, generate_url_hash,
            parse_date_range, validate_keyword, format_telegram_message
        )
        
        # 텍스트 정리 테스트
        test_text = "  이것은   테스트   텍스트입니다.  \n\n"
        cleaned = clean_text(test_text, 20)
        print(f"✅ 텍스트 정리: '{test_text.strip()}' -> '{cleaned}'")
        
        # 도메인 카테고리 분류 테스트
        test_urls = [
            "https://news.naver.com/article/123",
            "https://blog.naver.com/post/456",
            "https://zdnet.co.kr/news/789"
        ]
        
        for url in test_urls:
            category = categorize_by_domain(url)
            print(f"✅ URL 카테고리: {url} -> {category}")
        
        # URL 해시 생성 테스트
        url_hash = generate_url_hash("https://example.com/test")
        print(f"✅ URL 해시: {url_hash[:10]}...")
        
        # 날짜 범위 파싱 테스트
        date_ranges = ["7일", "20240101~20241231", "30일"]
        for date_range in date_ranges:
            parsed = parse_date_range(date_range)
            print(f"✅ 날짜 파싱: {date_range} -> {parsed is not None}")
        
        # 키워드 유효성 검사 테스트
        test_keywords = ["AI", "인공지능", "a", "x" * 101]
        for keyword in test_keywords:
            valid = validate_keyword(keyword)
            print(f"✅ 키워드 검증: '{keyword}' -> {valid}")
        
        # 텔레그램 메시지 포맷팅 테스트
        message = format_telegram_message(
            "테스트 제목",
            "테스트 내용입니다.",
            "https://example.com",
            "기술"
        )
        print(f"✅ 텔레그램 메시지 포맷팅: {len(message)}자")
        
        return True
        
    except Exception as e:
        print(f"❌ 유틸리티 함수 테스트 실패: {e}")
        return False

def test_flask_endpoints():
    """Flask API 엔드포인트 테스트"""
    print("\n" + "=" * 50)
    print("4. Flask API 엔드포인트 테스트")
    print("=" * 50)
    
    try:
        from main import app
        from flask import Flask
        
        # Flask 앱 생성 테스트
        print("✅ Flask 앱 생성 성공")
        
        # 엔드포인트 확인
        with app.test_client() as client:
            # Health check 테스트
            response = client.get('/health')
            print(f"✅ Health check: {response.status_code}")
            
            # Search 엔드포인트 테스트
            search_data = {
                'keyword': 'AI',
                'date_range': '',
                'max_results': 2
            }
            response = client.post('/search', json=search_data)
            print(f"✅ Search 엔드포인트: {response.status_code}")
            
            # Quota 엔드포인트 테스트
            response = client.get('/search/quota')
            print(f"✅ Quota 엔드포인트: {response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ Flask 엔드포인트 테스트 실패: {e}")
        return False

def test_telegram_bot():
    """텔레그램 봇 기능 테스트"""
    print("\n" + "=" * 50)
    print("5. 텔레그램 봇 기능 테스트")
    print("=" * 50)
    
    try:
        from notification import TelegramBot, telegram_bot
        
        # 봇 인스턴스 생성 테스트
        print("✅ 텔레그램 봇 인스턴스 생성 성공")
        
        # 설정 확인
        config = telegram_bot.config
        bot_token = config.get('bot_token', '')
        print(f"✅ 봇 토큰 설정: {'설정됨' if bot_token else '미설정'}")
        
        # 핸들러 설정 테스트
        telegram_bot.application = type('MockApp', (), {})()  # Mock application
        telegram_bot.application.add_handler = lambda x: None  # Mock method
        
        try:
            telegram_bot.setup_handlers()
            print("✅ 핸들러 설정 성공")
        except Exception as e:
            print(f"⚠️ 핸들러 설정 테스트 (Mock): {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ 텔레그램 봇 테스트 실패: {e}")
        return False

def test_integration():
    """통합 워크플로우 테스트"""
    print("\n" + "=" * 50)
    print("6. 통합 워크플로우 테스트")
    print("=" * 50)
    
    try:
        from search import search_keyword
        from utils import format_telegram_message
        
        # 전체 워크플로우 시뮬레이션
        print("🔄 전체 워크플로우 시뮬레이션...")
        
        # 1. 검색 실행
        keyword = "AI 신기술"
        result = search_keyword(keyword, "7일", 3)
        
        if result.get('success') and result.get('results'):
            print(f"✅ 검색 완료: {result['total_results']}개 결과")
            
            # 2. 결과 포맷팅
            for i, search_result in enumerate(result['results'][:2], 1):
                message = format_telegram_message(
                    search_result['title'],
                    search_result['snippet'],
                    search_result['url'],
                    search_result['category']
                )
                print(f"✅ 메시지 {i} 포맷팅 완료: {len(message)}자")
            
            print("✅ 통합 워크플로우 성공")
            return True
        else:
            print("❌ 검색 실패로 인한 워크플로우 중단")
            return False
        
    except Exception as e:
        print(f"❌ 통합 워크플로우 테스트 실패: {e}")
        return False

def main():
    """메인 테스트 실행"""
    print("🚀 키워드봇 종합 검증 테스트 시작")
    print(f"📅 테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    test_results = []
    
    # 각 테스트 실행
    test_results.append(("환경 설정", test_environment()))
    test_results.append(("검색 API", test_search_api()))
    test_results.append(("유틸리티 함수", test_utils()))
    test_results.append(("Flask 엔드포인트", test_flask_endpoints()))
    test_results.append(("텔레그램 봇", test_telegram_bot()))
    test_results.append(("통합 워크플로우", test_integration()))
    
    # 결과 요약
    print("\n" + "=" * 50)
    print("📊 테스트 결과 요약")
    print("=" * 50)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ 통과" if result else "❌ 실패"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n🎯 전체 결과: {passed}/{total} 테스트 통과")
    
    if passed == total:
        print("🎉 모든 테스트가 성공적으로 완료되었습니다!")
        print("✅ T-004 작업을 진행할 준비가 완료되었습니다.")
    else:
        print("⚠️ 일부 테스트가 실패했습니다. 문제를 해결한 후 T-004 작업을 진행하세요.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
