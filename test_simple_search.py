"""
간단한 Google Custom Search API 테스트
"""

import requests
import json
from urllib.parse import urlencode

def test_simple_search():
    """간단한 검색 테스트"""
    
    # API 설정
    api_key = "AIzaSyB2svtTYsF9xNXigjHPYYW-bkn1Zyy8akI"
    engine_id = "017576662512468239146:omuauf_lfve"
    base_url = "https://www.googleapis.com/customsearch/v1"
    
    # 검색 파라미터
    params = {
        'key': api_key,
        'cx': engine_id,
        'q': 'AI',
        'num': 3,
        'start': 1,
        'safe': 'off',
        'lr': 'lang_ko',
        'gl': 'kr'
    }
    
    # URL 구성
    query_string = urlencode(params)
    search_url = f"{base_url}?{query_string}"
    
    print(f"검색 URL: {search_url}")
    
    try:
        # API 요청
        response = requests.get(search_url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        print(f"응답 상태: {response.status_code}")
        print(f"검색 정보: {data.get('searchInformation', {})}")
        
        items = data.get('items', [])
        print(f"결과 수: {len(items)}")
        
        for i, item in enumerate(items, 1):
            print(f"\n{i}. {item.get('title', 'No title')}")
            print(f"   URL: {item.get('link', 'No URL')}")
            print(f"   스니펫: {item.get('snippet', 'No snippet')[:100]}...")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"API 요청 실패: {e}")
        return False
    except Exception as e:
        print(f"오류 발생: {e}")
        return False

def test_korean_search():
    """한국어 검색 테스트"""
    
    # API 설정
    api_key = "AIzaSyB2svtTYsF9xNXigjHPYYW-bkn1Zyy8akI"
    engine_id = "017576662512468239146:omuauf_lfve"
    base_url = "https://www.googleapis.com/customsearch/v1"
    
    # 한국어 검색 파라미터
    params = {
        'key': api_key,
        'cx': engine_id,
        'q': '인공지능',
        'num': 3,
        'start': 1,
        'safe': 'off',
        'lr': 'lang_ko',
        'gl': 'kr'
    }
    
    # URL 구성
    query_string = urlencode(params)
    search_url = f"{base_url}?{query_string}"
    
    print(f"\n한국어 검색 URL: {search_url}")
    
    try:
        # API 요청
        response = requests.get(search_url, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        print(f"응답 상태: {response.status_code}")
        
        items = data.get('items', [])
        print(f"한국어 검색 결과 수: {len(items)}")
        
        for i, item in enumerate(items, 1):
            print(f"\n{i}. {item.get('title', 'No title')}")
            print(f"   URL: {item.get('link', 'No URL')}")
            print(f"   스니펫: {item.get('snippet', 'No snippet')[:100]}...")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"한국어 검색 API 요청 실패: {e}")
        return False
    except Exception as e:
        print(f"한국어 검색 오류 발생: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Google Custom Search API 간단 테스트 시작\n")
    
    # 기본 검색 테스트
    print("=== 기본 검색 테스트 ===")
    success1 = test_simple_search()
    
    # 한국어 검색 테스트
    print("\n=== 한국어 검색 테스트 ===")
    success2 = test_korean_search()
    
    print(f"\n📊 테스트 결과:")
    print(f"기본 검색: {'✅ 성공' if success1 else '❌ 실패'}")
    print(f"한국어 검색: {'✅ 성공' if success2 else '❌ 실패'}")
    
    if success1 and success2:
        print("\n🎉 모든 테스트 성공! Google Custom Search API가 정상 작동합니다.")
    else:
        print("\n⚠️ 일부 테스트 실패. API 설정을 확인해주세요.")

