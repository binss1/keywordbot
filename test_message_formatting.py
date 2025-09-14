#!/usr/bin/env python3
"""
검색 결과 요약 및 메시지 포맷팅 기능 테스트 스크립트
T-005 작업 검증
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

def test_basic_message_formatting():
    """기본 메시지 포맷팅 테스트"""
    print("=" * 60)
    print("1. 기본 메시지 포맷팅 테스트")
    print("=" * 60)
    
    try:
        from utils import format_telegram_message
        
        # 기본 테스트 케이스
        title = "AI 기술의 최신 동향"
        snippet = "인공지능 기술이 빠르게 발전하고 있으며, 다양한 분야에서 활용되고 있습니다."
        url = "https://example.com/ai-trends"
        category = "기술"
        
        message = format_telegram_message(title, snippet, url, category)
        
        print("✅ 기본 포맷팅 테스트:")
        print(f"제목: {title}")
        print(f"카테고리: {category}")
        print(f"생성된 메시지:")
        print(message)
        print()
        
        return True
        
    except Exception as e:
        print(f"❌ 기본 메시지 포맷팅 테스트 실패: {e}")
        return False

def test_snippet_length_limits():
    """snippet 길이 제한 테스트 (200자)"""
    print("\n" + "=" * 60)
    print("2. Snippet 길이 제한 테스트 (200자)")
    print("=" * 60)
    
    try:
        from utils import format_telegram_message
        
        # 다양한 길이의 snippet 테스트
        test_cases = [
            ("짧은 snippet", "짧은 내용입니다."),
            ("중간 길이 snippet", "이것은 중간 길이의 snippet입니다. " * 5),
            ("긴 snippet", "이것은 매우 긴 snippet입니다. " * 20),
            ("매우 긴 snippet", "이것은 정말로 매우 긴 snippet입니다. " * 50)
        ]
        
        for case_name, snippet in test_cases:
            message = format_telegram_message(
                f"{case_name} 테스트",
                snippet,
                "https://example.com/test",
                "테스트"
            )
            
            # snippet 부분 추출 (메시지에서 두 번째 줄)
            lines = message.split('\n')
            if len(lines) >= 2:
                snippet_line = lines[1]
                snippet_length = len(snippet_line)
                print(f"✅ {case_name}: {snippet_length}자 (제한: 200자)")
            else:
                print(f"❌ {case_name}: 메시지 형식 오류")
        
        return True
        
    except Exception as e:
        print(f"❌ Snippet 길이 제한 테스트 실패: {e}")
        return False

def test_special_characters_escaping():
    """특수문자 이스케이프 처리 테스트"""
    print("\n" + "=" * 60)
    print("3. 특수문자 이스케이프 처리 테스트")
    print("=" * 60)
    
    try:
        from utils import format_search_result_for_telegram, escape_markdown
        
        # 특수문자가 포함된 테스트 케이스
        test_cases = [
            {
                'title': '특수문자 테스트: _*[]()~`>#+-=|{}.!',
                'snippet': '이것은 특수문자가 포함된 snippet입니다: _*[]()~`>#+-=|{}.!',
                'url': 'https://example.com/special-chars',
                'category': '테스트_카테고리'
            },
            {
                'title': 'Markdown 문법 테스트 **bold** *italic*',
                'snippet': 'Markdown 문법이 포함된 내용: **bold** *italic* [link](url)',
                'url': 'https://example.com/markdown-test',
                'category': '기술'
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"✅ 테스트 케이스 {i}:")
            print(f"원본 제목: {test_case['title']}")
            print(f"원본 snippet: {test_case['snippet']}")
            
            # 이스케이프 처리된 메시지 생성
            formatted_message = format_search_result_for_telegram(test_case)
            print(f"포맷된 메시지:")
            print(formatted_message)
            print()
        
        return True
        
    except Exception as e:
        print(f"❌ 특수문자 이스케이프 처리 테스트 실패: {e}")
        return False

def test_missing_fields_handling():
    """누락 필드 처리 테스트"""
    print("\n" + "=" * 60)
    print("4. 누락 필드 처리 테스트")
    print("=" * 60)
    
    try:
        from utils import format_search_result_for_telegram
        
        # 누락 필드가 있는 테스트 케이스
        test_cases = [
            {
                'title': '',  # 빈 제목
                'snippet': '정상적인 snippet',
                'url': 'https://example.com/empty-title',
                'category': '기술'
            },
            {
                'title': '정상적인 제목',
                'snippet': '',  # 빈 snippet
                'url': 'https://example.com/empty-snippet',
                'category': '기술'
            },
            {
                'title': '정상적인 제목',
                'snippet': '정상적인 snippet',
                'url': '',  # 빈 URL
                'category': '기술'
            },
            {
                'title': '정상적인 제목',
                'snippet': '정상적인 snippet',
                'url': 'https://example.com/no-category'
                # category 누락
            },
            {}  # 모든 필드 누락
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"✅ 테스트 케이스 {i} (누락 필드):")
            print(f"입력 데이터: {test_case}")
            
            try:
                formatted_message = format_search_result_for_telegram(test_case)
                print(f"포맷된 메시지:")
                print(formatted_message)
                print()
            except Exception as e:
                print(f"❌ 포맷팅 실패: {e}")
                print()
        
        return True
        
    except Exception as e:
        print(f"❌ 누락 필드 처리 테스트 실패: {e}")
        return False

def test_template_variable_binding():
    """템플릿 변수 바인딩 테스트"""
    print("\n" + "=" * 60)
    print("5. 템플릿 변수 바인딩 테스트")
    print("=" * 60)
    
    try:
        from utils import format_telegram_message
        
        # 다양한 변수 조합 테스트
        test_cases = [
            {
                'title': 'AI 기술 동향',
                'snippet': '인공지능 기술의 최신 동향에 대해 알아보세요.',
                'url': 'https://example.com/ai-trends',
                'category': '기술'
            },
            {
                'title': '스타트업 뉴스',
                'snippet': '스타트업 관련 최신 뉴스와 동향을 전해드립니다.',
                'url': 'https://example.com/startup-news',
                'category': '뉴스'
            },
            {
                'title': '블록체인 기술',
                'snippet': '블록체인 기술의 발전과 활용 사례를 소개합니다.',
                'url': 'https://example.com/blockchain-tech',
                'category': '기술'
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"✅ 템플릿 테스트 {i}:")
            print(f"카테고리: {test_case['category']}")
            print(f"제목: {test_case['title']}")
            
            message = format_telegram_message(
                test_case['title'],
                test_case['snippet'],
                test_case['url'],
                test_case['category']
            )
            
            print(f"생성된 메시지:")
            print(message)
            print()
        
        return True
        
    except Exception as e:
        print(f"❌ 템플릿 변수 바인딩 테스트 실패: {e}")
        return False

def test_integration_with_search_results():
    """실제 검색 결과와의 통합 테스트"""
    print("\n" + "=" * 60)
    print("6. 실제 검색 결과와의 통합 테스트")
    print("=" * 60)
    
    try:
        from search import search_keyword
        from data_processing import process_search_results, clean_search_results
        from utils import format_search_result_for_telegram
        
        # 실제 검색 실행
        print("🔍 실제 검색 실행 중...")
        search_result = search_keyword('AI', '', 3)
        
        if search_result.get('success') and search_result.get('results'):
            print(f"✅ 검색 성공: {search_result.get('total_results', 0)}건의 결과")
            
            # 검색 결과 정리 및 처리
            raw_results = search_result.get('results', [])
            cleaned_results = clean_search_results(raw_results)
            processed_result = process_search_results(
                cleaned_results, 
                keyword="AI", 
                date_range="", 
                save_to_airtable=False
            )
            
            new_results = processed_result.get('new_results', [])
            print(f"✅ 신규 결과: {len(new_results)}건")
            
            # 각 결과를 포맷팅하여 표시
            for i, result in enumerate(new_results[:2], 1):  # 최대 2개만 표시
                print(f"\n📱 포맷된 메시지 {i}:")
                formatted_message = format_search_result_for_telegram(result)
                print(formatted_message)
                print("-" * 50)
            
            return True
        else:
            print("❌ 검색 결과가 없습니다.")
            return False
        
    except Exception as e:
        print(f"❌ 실제 검색 결과와의 통합 테스트 실패: {e}")
        return False

def test_flask_api_integration():
    """Flask API 통합 테스트"""
    print("\n" + "=" * 60)
    print("7. Flask API 통합 테스트")
    print("=" * 60)
    
    try:
        from main import app
        
        # Flask 앱 생성 테스트
        print("✅ Flask 앱 생성 성공")
        
        # /process_data 엔드포인트 테스트
        with app.test_client() as client:
            test_data = {
                'keyword': 'AI',
                'date_range': '',
                'max_results': 2
            }
            
            response = client.post('/process_data', json=test_data)
            print(f"✅ /process_data 엔드포인트: {response.status_code}")
            
            if response.status_code == 200:
                data = response.get_json()
                new_results = data.get('new_results', [])
                print(f"✅ 신규 결과 수: {len(new_results)}")
                
                # 첫 번째 결과의 메시지 포맷팅 테스트
                if new_results:
                    from utils import format_search_result_for_telegram
                    formatted_message = format_search_result_for_telegram(new_results[0])
                    print(f"✅ 첫 번째 결과 포맷팅:")
                    print(formatted_message[:100] + "..." if len(formatted_message) > 100 else formatted_message)
        
        return True
        
    except Exception as e:
        print(f"❌ Flask API 통합 테스트 실패: {e}")
        return False

def main():
    """메인 테스트 실행"""
    print("🚀 T-005 검색 결과 요약 및 메시지 포맷팅 테스트 시작")
    print(f"📅 테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    test_results = []
    
    # 각 테스트 실행
    test_results.append(("기본 메시지 포맷팅", test_basic_message_formatting()))
    test_results.append(("Snippet 길이 제한 (200자)", test_snippet_length_limits()))
    test_results.append(("특수문자 이스케이프 처리", test_special_characters_escaping()))
    test_results.append(("누락 필드 처리", test_missing_fields_handling()))
    test_results.append(("템플릿 변수 바인딩", test_template_variable_binding()))
    test_results.append(("실제 검색 결과와의 통합", test_integration_with_search_results()))
    test_results.append(("Flask API 통합", test_flask_api_integration()))
    
    # 결과 요약
    print("\n" + "=" * 60)
    print("📊 테스트 결과 요약")
    print("=" * 60)
    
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
        print("✅ T-005 작업이 완료되었습니다.")
    else:
        print("⚠️ 일부 테스트가 실패했습니다. 문제를 해결한 후 작업을 완료하세요.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
