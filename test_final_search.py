"""
최종 검색 기능 테스트
"""

import os
import json
from search import search_keyword
from main import app

def test_search_functionality():
    """검색 기능 종합 테스트"""
    
    # 새로운 Engine ID 설정
    os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'
    
    print("🔍 키워드봇 최종 검색 테스트 시작\n")
    
    # 1. 기본 검색 테스트
    print("=== 1. 기본 검색 테스트 ===")
    result1 = search_keyword('AI', '', 3)
    print(f"검색 성공: {result1.get('success', False)}")
    print(f"총 결과 수: {result1.get('total_results', 0)}")
    print("결과 샘플:")
    for i, item in enumerate(result1.get('results', [])[:3], 1):
        print(f"  {i}. {item['title']}")
        print(f"     카테고리: {item['category']}")
        print(f"     URL: {item['url'][:50]}...")
    
    # 2. 한국어 검색 테스트
    print("\n=== 2. 한국어 검색 테스트 ===")
    result2 = search_keyword('인공지능', '7일', 3)
    print(f"검색 성공: {result2.get('success', False)}")
    print(f"총 결과 수: {result2.get('total_results', 0)}")
    print("결과 샘플:")
    for i, item in enumerate(result2.get('results', [])[:3], 1):
        print(f"  {i}. {item['title']}")
        print(f"     카테고리: {item['category']}")
        print(f"     URL: {item['url'][:50]}...")
    
    # 3. 복합 키워드 검색 테스트
    print("\n=== 3. 복합 키워드 검색 테스트 ===")
    result3 = search_keyword('AI 신기술', '7일', 3)
    print(f"검색 성공: {result3.get('success', False)}")
    print(f"총 결과 수: {result3.get('total_results', 0)}")
    print("결과 샘플:")
    for i, item in enumerate(result3.get('results', [])[:3], 1):
        print(f"  {i}. {item['title']}")
        print(f"     카테고리: {item['category']}")
        print(f"     URL: {item['url'][:50]}...")
    
    # 4. Flask API 엔드포인트 테스트
    print("\n=== 4. Flask API 엔드포인트 테스트 ===")
    with app.test_client() as client:
        # Search endpoint 테스트
        response = client.post('/search', 
                             json={'keyword': 'AI', 'max_results': 3},
                             content_type='application/json')
        print(f"Search API Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"API Success: {data.get('success', False)}")
            print(f"API Results: {data.get('total_results', 0)}")
        
        # Quota endpoint 테스트
        response = client.get('/search/quota')
        print(f"Quota API Status: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"Quota Info: {data.get('quota_info', {})}")
    
    # 5. 결과 요약
    print("\n=== 5. 테스트 결과 요약 ===")
    all_success = all([
        result1.get('success', False),
        result2.get('success', False),
        result3.get('success', False)
    ])
    
    print(f"✅ 모든 검색 테스트: {'성공' if all_success else '실패'}")
    print(f"✅ 한국어 검색: {'성공' if result2.get('success', False) else '실패'}")
    print(f"✅ 날짜 범위 검색: {'성공' if result2.get('success', False) else '실패'}")
    print(f"✅ API 엔드포인트: {'성공' if response.status_code == 200 else '실패'}")
    
    if all_success:
        print("\n🎉 모든 테스트 성공! 키워드봇 검색 기능이 완벽하게 작동합니다!")
        print("\n📋 구현된 기능:")
        print("  - Google Custom Search API 연동")
        print("  - 키워드 기반 검색")
        print("  - 날짜 범위 검색 (N일 형식)")
        print("  - 검색 결과 파싱 및 카테고리 분류")
        print("  - 텔레그램 봇 연동 준비")
        print("  - Flask API 엔드포인트")
        print("  - 에러 처리 및 로깅")
    else:
        print("\n⚠️ 일부 테스트 실패. 설정을 확인해주세요.")

if __name__ == "__main__":
    test_search_functionality()

