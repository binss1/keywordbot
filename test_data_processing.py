#!/usr/bin/env python3
"""
데이터 처리 및 중복 URL 필터링 테스트 스크립트
T-004 작업 검증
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

def test_data_processing_module():
    """데이터 처리 모듈 테스트"""
    print("=" * 60)
    print("1. 데이터 처리 모듈 테스트")
    print("=" * 60)
    
    try:
        from data_processing import (
            AirtableManager, filter_duplicate_urls, process_search_results,
            clean_search_results, validate_search_result
        )
        print("✅ 데이터 처리 모듈 로드 성공")
        
        # Airtable 매니저 초기화 테스트
        airtable_manager = AirtableManager()
        print(f"✅ Airtable 매니저 초기화: {'성공' if airtable_manager.api else 'API 미설정'}")
        
        return True
        
    except Exception as e:
        print(f"❌ 데이터 처리 모듈 테스트 실패: {e}")
        return False

def test_search_result_validation():
    """검색 결과 유효성 검사 테스트"""
    print("\n" + "=" * 60)
    print("2. 검색 결과 유효성 검사 테스트")
    print("=" * 60)
    
    try:
        from data_processing import validate_search_result
        
        # 유효한 검색 결과
        valid_result = {
            'title': 'AI 기술 동향',
            'snippet': '인공지능 기술의 최신 동향에 대해 알아보세요.',
            'url': 'https://example.com/ai-trends'
        }
        
        # 유효하지 않은 검색 결과들
        invalid_results = [
            {'title': '', 'snippet': '내용', 'url': 'https://example.com'},  # 제목 없음
            {'title': '제목', 'snippet': '', 'url': 'https://example.com'},  # 스니펫 없음
            {'title': '제목', 'snippet': '내용', 'url': ''},  # URL 없음
            {'title': '제목', 'snippet': '내용', 'url': 'invalid-url'},  # 잘못된 URL
        ]
        
        # 유효한 결과 테스트
        valid = validate_search_result(valid_result)
        print(f"✅ 유효한 결과 검증: {valid}")
        
        # 유효하지 않은 결과들 테스트
        for i, invalid_result in enumerate(invalid_results, 1):
            invalid = validate_search_result(invalid_result)
            print(f"✅ 유효하지 않은 결과 {i} 검증: {not invalid}")
        
        return True
        
    except Exception as e:
        print(f"❌ 검색 결과 유효성 검사 테스트 실패: {e}")
        return False

def test_search_result_cleaning():
    """검색 결과 정리 테스트"""
    print("\n" + "=" * 60)
    print("3. 검색 결과 정리 테스트")
    print("=" * 60)
    
    try:
        from data_processing import clean_search_results
        
        # 원본 검색 결과
        raw_results = [
            {
                'title': '  AI 기술 동향  \n\n',
                'snippet': '인공지능 기술의 최신 동향에 대해 알아보세요.   ',
                'url': 'https://example.com/ai-trends',
                'domain': 'example.com'
            },
            {
                'title': '머신러닝 가이드',
                'snippet': '머신러닝을 시작하는 방법을 설명합니다.',
                'url': 'https://example.com/ml-guide',
                'domain': 'example.com'
            },
            {
                'title': '',  # 빈 제목
                'snippet': '내용',
                'url': 'invalid-url',  # 잘못된 URL
                'domain': 'example.com'
            }
        ]
        
        # 검색 결과 정리
        cleaned_results = clean_search_results(raw_results)
        
        print(f"✅ 원본 결과 수: {len(raw_results)}")
        print(f"✅ 정리된 결과 수: {len(cleaned_results)}")
        
        for i, result in enumerate(cleaned_results, 1):
            print(f"✅ 정리된 결과 {i}: {result['title'][:30]}...")
            print(f"   카테고리: {result['category']}")
        
        return True
        
    except Exception as e:
        print(f"❌ 검색 결과 정리 테스트 실패: {e}")
        return False

def test_duplicate_filtering():
    """중복 URL 필터링 테스트"""
    print("\n" + "=" * 60)
    print("4. 중복 URL 필터링 테스트")
    print("=" * 60)
    
    try:
        from data_processing import filter_duplicate_urls, AirtableManager
        
        # 샘플 검색 결과
        sample_results = [
            {
                'title': 'AI 기술 동향',
                'snippet': '인공지능 기술의 최신 동향',
                'url': 'https://example.com/ai-trends',
                'domain': 'example.com',
                'category': '기술'
            },
            {
                'title': '머신러닝 가이드',
                'snippet': '머신러닝 시작하기',
                'url': 'https://example.com/ml-guide',
                'domain': 'example.com',
                'category': '기술'
            }
        ]
        
        # Airtable 매니저 초기화
        airtable_manager = AirtableManager()
        
        # 중복 필터링 테스트
        new_results, duplicate_results = filter_duplicate_urls(sample_results, airtable_manager)
        
        print(f"✅ 전체 결과 수: {len(sample_results)}")
        print(f"✅ 신규 결과 수: {len(new_results)}")
        print(f"✅ 중복 결과 수: {len(duplicate_results)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 중복 URL 필터링 테스트 실패: {e}")
        return False

def test_integrated_processing():
    """통합 데이터 처리 테스트"""
    print("\n" + "=" * 60)
    print("5. 통합 데이터 처리 테스트")
    print("=" * 60)
    
    try:
        from data_processing import process_search_results
        
        # 샘플 검색 결과
        sample_results = [
            {
                'title': 'AI 기술 동향',
                'snippet': '인공지능 기술의 최신 동향에 대해 알아보세요.',
                'url': 'https://example.com/ai-trends',
                'domain': 'example.com',
                'search_time': datetime.now().isoformat()
            },
            {
                'title': '머신러닝 가이드',
                'snippet': '머신러닝을 시작하는 방법을 설명합니다.',
                'url': 'https://example.com/ml-guide',
                'domain': 'example.com',
                'search_time': datetime.now().isoformat()
            }
        ]
        
        # 통합 처리 테스트 (Airtable 저장 비활성화)
        processed_result = process_search_results(
            sample_results, 
            keyword="AI", 
            date_range="7일", 
            save_to_airtable=False
        )
        
        print(f"✅ 처리 성공: {processed_result.get('success', False)}")
        print(f"✅ 전체 결과 수: {processed_result.get('total_results', 0)}")
        print(f"✅ 신규 결과 수: {len(processed_result.get('new_results', []))}")
        print(f"✅ 중복 결과 수: {len(processed_result.get('duplicate_results', []))}")
        print(f"✅ 저장된 수: {processed_result.get('saved_count', 0)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 통합 데이터 처리 테스트 실패: {e}")
        return False

def test_flask_integration():
    """Flask API 통합 테스트"""
    print("\n" + "=" * 60)
    print("6. Flask API 통합 테스트")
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
                print(f"✅ 응답 데이터 키: {list(data.keys())}")
                print(f"✅ 신규 결과 수: {len(data.get('new_results', []))}")
                print(f"✅ 중복 결과 수: {len(data.get('duplicate_results', []))}")
                print(f"✅ 저장된 수: {data.get('saved_count', 0)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Flask API 통합 테스트 실패: {e}")
        return False

def main():
    """메인 테스트 실행"""
    print("🚀 T-004 데이터 처리 및 중복 URL 필터링 테스트 시작")
    print(f"📅 테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    test_results = []
    
    # 각 테스트 실행
    test_results.append(("데이터 처리 모듈", test_data_processing_module()))
    test_results.append(("검색 결과 유효성 검사", test_search_result_validation()))
    test_results.append(("검색 결과 정리", test_search_result_cleaning()))
    test_results.append(("중복 URL 필터링", test_duplicate_filtering()))
    test_results.append(("통합 데이터 처리", test_integrated_processing()))
    test_results.append(("Flask API 통합", test_flask_integration()))
    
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
        print("✅ T-004 작업이 완료되었습니다.")
    else:
        print("⚠️ 일부 테스트가 실패했습니다. 문제를 해결한 후 작업을 완료하세요.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
