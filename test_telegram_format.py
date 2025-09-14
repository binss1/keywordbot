"""
텔레그램 메시지 포맷팅 테스트
"""

import os
from search import search_keyword
from utils import format_telegram_message

def test_telegram_formatting():
    """텔레그램 메시지 포맷팅 테스트"""
    
    # Engine ID 설정
    os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'
    
    print("📱 텔레그램 메시지 포맷팅 테스트\n")
    
    # 검색 실행
    result = search_keyword('AI', '', 2)
    
    if result.get('success') and result.get('results'):
        print(f"검색 성공: {result['total_results']}건의 결과")
        print("\n=== 텔레그램 메시지 포맷 ===\n")
        
        for i, item in enumerate(result['results'], 1):
            message = format_telegram_message(
                item['title'],
                item['snippet'],
                item['url'],
                item['category']
            )
            
            print(f"메시지 {i}:")
            print(message)
            print("\n" + "="*50 + "\n")
    else:
        print("검색 결과가 없습니다.")

if __name__ == "__main__":
    test_telegram_formatting()

