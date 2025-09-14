#!/usr/bin/env python3
"""
통합 테스트 스위트
T-010 작업: 전체 기능 통합 테스트, 성능 및 정확도 검증
"""

import os
import sys
import asyncio
import pytest
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List

# 환경 변수 설정
os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class IntegrationTestSuite:
    """통합 테스트 스위트 클래스"""
    
    def __init__(self):
        """통합 테스트 스위트 초기화"""
        self.test_results = []
        self.performance_metrics = {}
        self.accuracy_metrics = {}
        
    def setup_test_environment(self):
        """테스트 환경 설정"""
        print("🔧 테스트 환경 설정 중...")
        
        # 필요한 모듈 임포트
        try:
            from search import search_keyword, get_search_quota_info
            from data_processing import process_search_results, clean_search_results
            from airtable_service import get_airtable_service
            from notification_service import get_notification_service
            from make_workflow import get_workflow_manager
            from security import validate_environment_security
            
            self.search_module = search_keyword
            self.data_processing_module = process_search_results
            self.airtable_service = get_airtable_service()
            self.notification_service = get_notification_service()
            self.workflow_manager = get_workflow_manager()
            self.security_validator = validate_environment_security
            
            print("✅ 모든 모듈 임포트 성공")
            return True
            
        except Exception as e:
            print(f"❌ 모듈 임포트 실패: {e}")
            return False
    
    def test_end_to_end_workflow(self) -> bool:
        """전체 워크플로우 통합 테스트"""
        print("\n" + "=" * 60)
        print("1. 전체 워크플로우 통합 테스트")
        print("=" * 60)
        
        try:
            start_time = time.time()
            
            # 1단계: 키워드 검색
            print("🔍 1단계: 키워드 검색 테스트")
            search_result = self.search_module("AI", "", 5)
            
            if not search_result.get('success', False):
                print(f"❌ 검색 실패: {search_result.get('error', 'Unknown error')}")
                return False
            
            search_results = search_result.get('results', [])
            print(f"✅ 검색 성공: {len(search_results)}개 결과")
            
            # 2단계: 데이터 처리
            print("\n📊 2단계: 데이터 처리 테스트")
            processed_results = self.data_processing_module(search_results)
            
            if not processed_results.get('success', False):
                print(f"❌ 데이터 처리 실패: {processed_results.get('error', 'Unknown error')}")
                return False
            
            processed_data = processed_results.get('processed_results', [])
            print(f"✅ 데이터 처리 성공: {len(processed_data)}개 결과")
            
            # 3단계: Airtable 저장
            print("\n💾 3단계: Airtable 저장 테스트")
            if self.airtable_service:
                save_results = []
                for result in processed_data[:3]:  # 처음 3개만 테스트
                    try:
                        success = asyncio.run(self.airtable_service.save_search_result(result))
                        save_results.append(success)
                    except Exception as e:
                        print(f"⚠️ 저장 오류: {e}")
                        save_results.append(False)
                
                successful_saves = sum(save_results)
                print(f"✅ Airtable 저장: {successful_saves}/{len(save_results)}개 성공")
            else:
                print("⚠️ Airtable 서비스 사용 불가 (개발 환경)")
            
            # 4단계: 알림 전송 (시뮬레이션)
            print("\n📱 4단계: 알림 전송 테스트")
            if self.notification_service:
                try:
                    # 실제 전송 대신 메시지 포맷팅만 테스트
                    from utils import format_search_result_for_telegram
                    formatted_message = format_search_result_for_telegram(processed_data[0] if processed_data else {})
                    print(f"✅ 알림 메시지 포맷팅 성공: {len(formatted_message)}자")
                except Exception as e:
                    print(f"⚠️ 알림 포맷팅 오류: {e}")
            else:
                print("⚠️ 알림 서비스 사용 불가 (개발 환경)")
            
            # 전체 실행 시간 측정
            total_time = time.time() - start_time
            self.performance_metrics['end_to_end_time'] = total_time
            
            print(f"\n⏱️ 전체 워크플로우 실행 시간: {total_time:.2f}초")
            
            # 성능 기준 확인 (5분 = 300초)
            if total_time <= 300:
                print("✅ 성능 기준 충족 (≤5분)")
                return True
            else:
                print("❌ 성능 기준 초과 (>5분)")
                return False
                
        except Exception as e:
            print(f"❌ 전체 워크플로우 테스트 실패: {e}")
            return False
    
    def test_search_accuracy(self) -> bool:
        """검색 정확도 테스트"""
        print("\n" + "=" * 60)
        print("2. 검색 정확도 테스트")
        print("=" * 60)
        
        try:
            test_keywords = ["AI", "머신러닝", "딥러닝", "자연어처리"]
            accuracy_results = []
            
            for keyword in test_keywords:
                print(f"🔍 키워드 '{keyword}' 검색 테스트")
                
                start_time = time.time()
                result = self.search_module(keyword, "", 10)
                search_time = time.time() - start_time
                
                if result.get('success', False):
                    results = result.get('results', [])
                    
                    # 정확도 검증: 키워드가 제목이나 내용에 포함되는지 확인
                    relevant_results = 0
                    for item in results:
                        title = item.get('title', '').lower()
                        snippet = item.get('snippet', '').lower()
                        keyword_lower = keyword.lower()
                        
                        if keyword_lower in title or keyword_lower in snippet:
                            relevant_results += 1
                    
                    accuracy = relevant_results / len(results) if results else 0
                    accuracy_results.append(accuracy)
                    
                    print(f"   - 결과 수: {len(results)}")
                    print(f"   - 관련 결과: {relevant_results}")
                    print(f"   - 정확도: {accuracy:.2%}")
                    print(f"   - 검색 시간: {search_time:.2f}초")
                else:
                    print(f"   - 검색 실패: {result.get('error', 'Unknown error')}")
                    accuracy_results.append(0)
            
            # 전체 정확도 계산
            overall_accuracy = sum(accuracy_results) / len(accuracy_results)
            self.accuracy_metrics['search_accuracy'] = overall_accuracy
            
            print(f"\n📊 전체 검색 정확도: {overall_accuracy:.2%}")
            
            # 정확도 기준 확인 (95% 이상)
            if overall_accuracy >= 0.95:
                print("✅ 정확도 기준 충족 (≥95%)")
                return True
            else:
                print("❌ 정확도 기준 미충족 (<95%)")
                return False
                
        except Exception as e:
            print(f"❌ 검색 정확도 테스트 실패: {e}")
            return False
    
    def test_data_processing_accuracy(self) -> bool:
        """데이터 처리 정확도 테스트"""
        print("\n" + "=" * 60)
        print("3. 데이터 처리 정확도 테스트")
        print("=" * 60)
        
        try:
            # 테스트용 검색 결과 생성
            test_results = [
                {
                    'title': 'AI 기술의 발전',
                    'url': 'https://example.com/ai-tech',
                    'snippet': '인공지능 기술이 빠르게 발전하고 있습니다.',
                    'displayLink': 'example.com'
                },
                {
                    'title': '머신러닝 알고리즘',
                    'url': 'https://example.com/ml-algorithm',
                    'snippet': '새로운 머신러닝 알고리즘이 개발되었습니다.',
                    'displayLink': 'example.com'
                }
            ]
            
            # 데이터 처리 실행
            processed_result = self.data_processing_module(test_results)
            
            if not processed_result.get('success', False):
                print(f"❌ 데이터 처리 실패: {processed_result.get('error', 'Unknown error')}")
                return False
            
            processed_data = processed_result.get('processed_results', [])
            
            # 처리 결과 검증
            validation_results = []
            
            for original, processed in zip(test_results, processed_data):
                # 필수 필드 존재 확인
                required_fields = ['title', 'url', 'snippet', 'category', 'url_hash']
                field_validation = all(field in processed for field in required_fields)
                
                # 데이터 무결성 확인
                data_integrity = (
                    processed['title'] == original['title'] and
                    processed['url'] == original['url'] and
                    processed['snippet'] == original['snippet']
                )
                
                # URL 해시 생성 확인
                url_hash_valid = len(processed.get('url_hash', '')) > 0
                
                validation_results.append(field_validation and data_integrity and url_hash_valid)
            
            accuracy = sum(validation_results) / len(validation_results)
            self.accuracy_metrics['data_processing_accuracy'] = accuracy
            
            print(f"📊 데이터 처리 정확도: {accuracy:.2%}")
            
            # 정확도 기준 확인 (95% 이상)
            if accuracy >= 0.95:
                print("✅ 데이터 처리 정확도 기준 충족 (≥95%)")
                return True
            else:
                print("❌ 데이터 처리 정확도 기준 미충족 (<95%)")
                return False
                
        except Exception as e:
            print(f"❌ 데이터 처리 정확도 테스트 실패: {e}")
            return False
    
    def test_duplicate_detection(self) -> bool:
        """중복 URL 감지 테스트"""
        print("\n" + "=" * 60)
        print("4. 중복 URL 감지 테스트")
        print("=" * 60)
        
        try:
            # 중복 URL이 포함된 테스트 데이터
            test_results = [
                {
                    'title': '첫 번째 기사',
                    'url': 'https://example.com/article1',
                    'snippet': '첫 번째 기사 내용입니다.',
                    'displayLink': 'example.com'
                },
                {
                    'title': '두 번째 기사',
                    'url': 'https://example.com/article2',
                    'snippet': '두 번째 기사 내용입니다.',
                    'displayLink': 'example.com'
                },
                {
                    'title': '첫 번째 기사 (중복)',
                    'url': 'https://example.com/article1',  # 동일한 URL
                    'snippet': '첫 번째 기사 내용입니다.',
                    'displayLink': 'example.com'
                }
            ]
            
            # 데이터 처리 실행
            processed_result = self.data_processing_module(test_results)
            
            if not processed_result.get('success', False):
                print(f"❌ 데이터 처리 실패: {processed_result.get('error', 'Unknown error')}")
                return False
            
            processed_data = processed_result.get('processed_results', [])
            unique_urls = set(item['url'] for item in processed_data)
            
            # 중복 제거 확인
            expected_unique_count = 2  # 3개 중 1개 중복 제거
            actual_unique_count = len(unique_urls)
            
            duplicate_removal_rate = (len(test_results) - actual_unique_count) / len(test_results)
            
            print(f"📊 원본 결과 수: {len(test_results)}")
            print(f"📊 중복 제거 후: {actual_unique_count}")
            print(f"📊 중복 제거율: {duplicate_removal_rate:.2%}")
            
            # 중복 제거 기준 확인 (5% 이하 중복률)
            if duplicate_removal_rate <= 0.05:
                print("✅ 중복 제거 기준 충족 (≤5% 중복률)")
                return True
            else:
                print("❌ 중복 제거 기준 미충족 (>5% 중복률)")
                return False
                
        except Exception as e:
            print(f"❌ 중복 URL 감지 테스트 실패: {e}")
            return False
    
    def test_performance_benchmarks(self) -> bool:
        """성능 벤치마크 테스트"""
        print("\n" + "=" * 60)
        print("5. 성능 벤치마크 테스트")
        print("=" * 60)
        
        try:
            performance_tests = []
            
            # 1. 검색 성능 테스트
            print("🔍 검색 성능 테스트")
            start_time = time.time()
            search_result = self.search_module("AI", "", 10)
            search_time = time.time() - start_time
            
            performance_tests.append({
                'test': 'search',
                'time': search_time,
                'threshold': 30.0,  # 30초 이내
                'passed': search_time <= 30.0
            })
            
            print(f"   - 검색 시간: {search_time:.2f}초 (기준: ≤30초)")
            
            # 2. 데이터 처리 성능 테스트
            if search_result.get('success', False):
                print("\n📊 데이터 처리 성능 테스트")
                start_time = time.time()
                processed_result = self.data_processing_module(search_result.get('results', []))
                processing_time = time.time() - start_time
                
                performance_tests.append({
                    'test': 'data_processing',
                    'time': processing_time,
                    'threshold': 5.0,  # 5초 이내
                    'passed': processing_time <= 5.0
                })
                
                print(f"   - 처리 시간: {processing_time:.2f}초 (기준: ≤5초)")
            
            # 3. 전체 워크플로우 성능 (이미 측정됨)
            if 'end_to_end_time' in self.performance_metrics:
                end_to_end_time = self.performance_metrics['end_to_end_time']
                performance_tests.append({
                    'test': 'end_to_end',
                    'time': end_to_end_time,
                    'threshold': 300.0,  # 5분 이내
                    'passed': end_to_end_time <= 300.0
                })
                
                print(f"\n⏱️ 전체 워크플로우 시간: {end_to_end_time:.2f}초 (기준: ≤300초)")
            
            # 성능 테스트 결과 요약
            passed_tests = sum(1 for test in performance_tests if test['passed'])
            total_tests = len(performance_tests)
            
            print(f"\n📊 성능 테스트 결과: {passed_tests}/{total_tests} 통과")
            
            for test in performance_tests:
                status = "✅ 통과" if test['passed'] else "❌ 실패"
                print(f"   - {test['test']}: {test['time']:.2f}초 {status}")
            
            self.performance_metrics['benchmark_results'] = performance_tests
            
            return passed_tests == total_tests
            
        except Exception as e:
            print(f"❌ 성능 벤치마크 테스트 실패: {e}")
            return False
    
    def test_security_validation(self) -> bool:
        """보안 검증 테스트"""
        print("\n" + "=" * 60)
        print("6. 보안 검증 테스트")
        print("=" * 60)
        
        try:
            # 환경 보안 검증
            security_results = self.security_validator()
            
            print("🔒 보안 검증 결과:")
            print(f"   - 암호화 키 설정: {security_results['encryption_key_configured']}")
            print(f"   - API 키 유효성:")
            
            api_keys_valid = True
            for service, is_valid in security_results['api_keys_valid'].items():
                status = "✅ 유효" if is_valid else "❌ 무효"
                print(f"     - {service}: {status}")
                if not is_valid:
                    api_keys_valid = False
            
            # 보안 이슈 확인
            security_issues = security_results.get('security_issues', [])
            if security_issues:
                print("⚠️ 보안 이슈:")
                for issue in security_issues:
                    print(f"   - {issue}")
            else:
                print("✅ 보안 이슈 없음")
            
            # 보안 검증 통과 기준
            security_passed = (
                api_keys_valid and
                len(security_issues) == 0
            )
            
            if security_passed:
                print("✅ 보안 검증 통과")
            else:
                print("❌ 보안 검증 실패")
            
            return security_passed
            
        except Exception as e:
            print(f"❌ 보안 검증 테스트 실패: {e}")
            return False
    
    def generate_test_report(self) -> Dict[str, Any]:
        """테스트 결과 보고서 생성"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'test_results': self.test_results,
            'performance_metrics': self.performance_metrics,
            'accuracy_metrics': self.accuracy_metrics,
            'summary': {
                'total_tests': len(self.test_results),
                'passed_tests': sum(1 for result in self.test_results if result['passed']),
                'overall_success_rate': 0.0
            }
        }
        
        if report['summary']['total_tests'] > 0:
            report['summary']['overall_success_rate'] = (
                report['summary']['passed_tests'] / report['summary']['total_tests']
            )
        
        return report
    
    def run_all_tests(self) -> bool:
        """모든 통합 테스트 실행"""
        print("🚀 통합 테스트 스위트 시작")
        print(f"📅 테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 테스트 환경 설정
        if not self.setup_test_environment():
            return False
        
        # 테스트 실행
        tests = [
            ("전체 워크플로우", self.test_end_to_end_workflow),
            ("검색 정확도", self.test_search_accuracy),
            ("데이터 처리 정확도", self.test_data_processing_accuracy),
            ("중복 URL 감지", self.test_duplicate_detection),
            ("성능 벤치마크", self.test_performance_benchmarks),
            ("보안 검증", self.test_security_validation)
        ]
        
        for test_name, test_func in tests:
            try:
                result = test_func()
                self.test_results.append({
                    'name': test_name,
                    'passed': result,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                print(f"❌ {test_name} 테스트 실행 중 오류: {e}")
                self.test_results.append({
                    'name': test_name,
                    'passed': False,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
        
        # 결과 요약
        report = self.generate_test_report()
        
        print("\n" + "=" * 60)
        print("📊 통합 테스트 결과 요약")
        print("=" * 60)
        
        for result in self.test_results:
            status = "✅ 통과" if result['passed'] else "❌ 실패"
            print(f"{result['name']}: {status}")
        
        print(f"\n🎯 전체 결과: {report['summary']['passed_tests']}/{report['summary']['total_tests']} 테스트 통과")
        print(f"📈 성공률: {report['summary']['overall_success_rate']:.1%}")
        
        # 성능 메트릭 요약
        if self.performance_metrics:
            print("\n⏱️ 성능 메트릭:")
            for metric, value in self.performance_metrics.items():
                if isinstance(value, (int, float)):
                    print(f"   - {metric}: {value:.2f}")
        
        # 정확도 메트릭 요약
        if self.accuracy_metrics:
            print("\n🎯 정확도 메트릭:")
            for metric, value in self.accuracy_metrics.items():
                if isinstance(value, (int, float)):
                    print(f"   - {metric}: {value:.2%}")
        
        success = report['summary']['passed_tests'] == report['summary']['total_tests']
        
        if success:
            print("\n🎉 모든 통합 테스트가 성공적으로 완료되었습니다!")
            print("✅ MVP 런칭 준비가 완료되었습니다.")
        else:
            print("\n⚠️ 일부 테스트가 실패했습니다. 문제를 해결한 후 배포하세요.")
        
        return success


def main():
    """메인 함수"""
    test_suite = IntegrationTestSuite()
    success = test_suite.run_all_tests()
    
    # 테스트 보고서 저장
    report = test_suite.generate_test_report()
    
    import json
    with open('integration_test_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 테스트 보고서가 integration_test_report.json에 저장되었습니다.")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
