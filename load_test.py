#!/usr/bin/env python3
"""
Load 테스트 스크립트 (Locust 기반)
T-010 작업: 성능 및 부하 테스트 수행
"""

import os
import time
import random
import json
from locust import HttpUser, task, between
from typing import Dict, Any

# 환경 변수 설정
os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'


class KeywordBotUser(HttpUser):
    """키워드봇 사용자 시뮬레이션 클래스"""
    
    wait_time = between(1, 3)  # 요청 간 대기 시간 (1-3초)
    
    def on_start(self):
        """사용자 세션 시작 시 실행"""
        print(f"🚀 사용자 {self.user_id} 세션 시작")
        
        # 테스트용 키워드 목록
        self.test_keywords = [
            "AI", "머신러닝", "딥러닝", "자연어처리", "컴퓨터비전",
            "데이터사이언스", "빅데이터", "클라우드", "블록체인", "IoT"
        ]
        
        # 성능 메트릭 초기화
        self.response_times = []
        self.error_count = 0
        self.success_count = 0
    
    @task(3)
    def test_health_check(self):
        """헬스 체크 엔드포인트 테스트 (가중치: 3)"""
        with self.client.get("/health", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
                self.success_count += 1
            else:
                response.failure(f"Health check failed with status {response.status_code}")
                self.error_count += 1
    
    @task(5)
    def test_search_endpoint(self):
        """검색 엔드포인트 테스트 (가중치: 5)"""
        keyword = random.choice(self.test_keywords)
        
        payload = {
            "keyword": keyword,
            "date_range": "",
            "max_results": random.randint(5, 10)
        }
        
        start_time = time.time()
        
        with self.client.post("/search", 
                            json=payload, 
                            catch_response=True,
                            headers={"Content-Type": "application/json"}) as response:
            
            response_time = time.time() - start_time
            self.response_times.append(response_time)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if data.get('success', False):
                        response.success()
                        self.success_count += 1
                    else:
                        response.failure(f"Search failed: {data.get('error', 'Unknown error')}")
                        self.error_count += 1
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
                    self.error_count += 1
            else:
                response.failure(f"HTTP {response.status_code}")
                self.error_count += 1
    
    @task(2)
    def test_workflow_execution(self):
        """워크플로우 실행 엔드포인트 테스트 (가중치: 2)"""
        keyword = random.choice(self.test_keywords)
        
        payload = {
            "keyword": keyword,
            "date_range": "",
            "max_results": 5,
            "chat_id": f"test_chat_{self.user_id}"
        }
        
        start_time = time.time()
        
        with self.client.post("/workflow/execute", 
                            json=payload, 
                            catch_response=True,
                            headers={"Content-Type": "application/json"}) as response:
            
            response_time = time.time() - start_time
            self.response_times.append(response_time)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if data.get('success', False):
                        response.success()
                        self.success_count += 1
                    else:
                        response.failure(f"Workflow execution failed: {data.get('error', 'Unknown error')}")
                        self.error_count += 1
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
                    self.error_count += 1
            else:
                response.failure(f"HTTP {response.status_code}")
                self.error_count += 1
    
    @task(1)
    def test_workflow_stats(self):
        """워크플로우 통계 엔드포인트 테스트 (가중치: 1)"""
        with self.client.get("/workflow/stats", catch_response=True) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    response.success()
                    self.success_count += 1
                except json.JSONDecodeError:
                    response.failure("Invalid JSON response")
                    self.error_count += 1
            else:
                response.failure(f"HTTP {response.status_code}")
                self.error_count += 1
    
    def on_stop(self):
        """사용자 세션 종료 시 실행"""
        total_requests = self.success_count + self.error_count
        success_rate = (self.success_count / total_requests * 100) if total_requests > 0 else 0
        
        avg_response_time = sum(self.response_times) / len(self.response_times) if self.response_times else 0
        
        print(f"👤 사용자 {self.user_id} 세션 종료:")
        print(f"   - 총 요청 수: {total_requests}")
        print(f"   - 성공률: {success_rate:.1f}%")
        print(f"   - 평균 응답 시간: {avg_response_time:.2f}초")


class LoadTestConfig:
    """Load 테스트 설정 클래스"""
    
    def __init__(self):
        """Load 테스트 설정 초기화"""
        self.configs = {
            'light_load': {
                'users': 10,
                'spawn_rate': 2,
                'run_time': '2m',
                'description': '가벼운 부하 테스트 (10명 동시 사용자)'
            },
            'medium_load': {
                'users': 50,
                'spawn_rate': 5,
                'run_time': '5m',
                'description': '중간 부하 테스트 (50명 동시 사용자)'
            },
            'heavy_load': {
                'users': 100,
                'spawn_rate': 10,
                'run_time': '10m',
                'description': '높은 부하 테스트 (100명 동시 사용자)'
            },
            'stress_test': {
                'users': 200,
                'spawn_rate': 20,
                'run_time': '15m',
                'description': '스트레스 테스트 (200명 동시 사용자)'
            }
        }
    
    def get_config(self, test_type: str) -> Dict[str, Any]:
        """테스트 설정 조회"""
        return self.configs.get(test_type, self.configs['light_load'])
    
    def list_configs(self) -> None:
        """사용 가능한 테스트 설정 목록 출력"""
        print("📋 사용 가능한 Load 테스트 설정:")
        for key, config in self.configs.items():
            print(f"   - {key}: {config['description']}")
            print(f"     사용자: {config['users']}명, 생성률: {config['spawn_rate']}/초, 시간: {config['run_time']}")


def run_load_test(test_type: str = 'light_load', host: str = 'http://localhost:8080'):
    """Load 테스트 실행"""
    config = LoadTestConfig()
    test_config = config.get_config(test_type)
    
    print(f"🚀 Load 테스트 시작: {test_config['description']}")
    print(f"🌐 대상 호스트: {host}")
    print(f"👥 동시 사용자: {test_config['users']}명")
    print(f"⚡ 사용자 생성률: {test_config['spawn_rate']}명/초")
    print(f"⏱️ 테스트 시간: {test_config['run_time']}")
    
    # Locust 명령어 구성
    cmd = [
        'locust',
        '-f', 'load_test.py',
        '--host', host,
        '--users', str(test_config['users']),
        '--spawn-rate', str(test_config['spawn_rate']),
        '--run-time', test_config['run_time'],
        '--headless',
        '--html', f'load_test_report_{test_type}.html',
        '--csv', f'load_test_results_{test_type}'
    ]
    
    print(f"\n🔧 실행 명령어: {' '.join(cmd)}")
    
    import subprocess
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Load 테스트 완료")
            print(f"📄 HTML 보고서: load_test_report_{test_type}.html")
            print(f"📊 CSV 결과: load_test_results_{test_type}_*.csv")
        else:
            print("❌ Load 테스트 실패")
            print(f"오류: {result.stderr}")
        
        return result.returncode == 0
        
    except FileNotFoundError:
        print("❌ Locust가 설치되지 않았습니다.")
        print("설치 명령어: pip install locust")
        return False


def analyze_load_test_results(test_type: str = 'light_load') -> Dict[str, Any]:
    """Load 테스트 결과 분석"""
    try:
        import pandas as pd
        
        # CSV 파일 읽기
        stats_file = f'load_test_results_{test_type}_stats.csv'
        if not os.path.exists(stats_file):
            print(f"❌ 결과 파일을 찾을 수 없습니다: {stats_file}")
            return {}
        
        df = pd.read_csv(stats_file)
        
        # 결과 분석
        analysis = {
            'test_type': test_type,
            'total_requests': df['Request Count'].sum(),
            'total_failures': df['Failure Count'].sum(),
            'success_rate': (1 - df['Failure Count'].sum() / df['Request Count'].sum()) * 100,
            'avg_response_time': df['Average Response Time'].mean(),
            'max_response_time': df['Average Response Time'].max(),
            'min_response_time': df['Average Response Time'].min(),
            'requests_per_second': df['Requests/s'].mean()
        }
        
        print(f"\n📊 Load 테스트 결과 분석 ({test_type}):")
        print(f"   - 총 요청 수: {analysis['total_requests']:,}")
        print(f"   - 총 실패 수: {analysis['total_failures']:,}")
        print(f"   - 성공률: {analysis['success_rate']:.1f}%")
        print(f"   - 평균 응답 시간: {analysis['avg_response_time']:.2f}ms")
        print(f"   - 최대 응답 시간: {analysis['max_response_time']:.2f}ms")
        print(f"   - 최소 응답 시간: {analysis['min_response_time']:.2f}ms")
        print(f"   - 초당 요청 수: {analysis['requests_per_second']:.1f}")
        
        # 성능 기준 확인
        performance_criteria = {
            'success_rate_threshold': 95.0,  # 95% 이상
            'avg_response_time_threshold': 5000.0,  # 5초 이하
            'max_response_time_threshold': 30000.0  # 30초 이하
        }
        
        criteria_met = (
            analysis['success_rate'] >= performance_criteria['success_rate_threshold'] and
            analysis['avg_response_time'] <= performance_criteria['avg_response_time_threshold'] and
            analysis['max_response_time'] <= performance_criteria['max_response_time_threshold']
        )
        
        print(f"\n🎯 성능 기준 충족 여부:")
        print(f"   - 성공률 ≥95%: {'✅' if analysis['success_rate'] >= 95.0 else '❌'} ({analysis['success_rate']:.1f}%)")
        print(f"   - 평균 응답시간 ≤5초: {'✅' if analysis['avg_response_time'] <= 5000.0 else '❌'} ({analysis['avg_response_time']:.2f}ms)")
        print(f"   - 최대 응답시간 ≤30초: {'✅' if analysis['max_response_time'] <= 30000.0 else '❌'} ({analysis['max_response_time']:.2f}ms)")
        
        analysis['criteria_met'] = criteria_met
        
        return analysis
        
    except ImportError:
        print("❌ pandas가 설치되지 않았습니다. 결과 분석을 건너뜁니다.")
        return {}
    except Exception as e:
        print(f"❌ 결과 분석 중 오류: {e}")
        return {}


def main():
    """메인 함수"""
    import argparse
    
    parser = argparse.ArgumentParser(description='키워드봇 Load 테스트')
    parser.add_argument('--test-type', 
                       choices=['light_load', 'medium_load', 'heavy_load', 'stress_test'],
                       default='light_load',
                       help='테스트 유형 선택')
    parser.add_argument('--host', 
                       default='http://localhost:8080',
                       help='테스트 대상 호스트')
    parser.add_argument('--analyze-only', 
                       action='store_true',
                       help='기존 결과만 분석')
    parser.add_argument('--list-configs', 
                       action='store_true',
                       help='사용 가능한 테스트 설정 목록 출력')
    
    args = parser.parse_args()
    
    if args.list_configs:
        config = LoadTestConfig()
        config.list_configs()
        return
    
    if args.analyze_only:
        analyze_load_test_results(args.test_type)
        return
    
    # Load 테스트 실행
    success = run_load_test(args.test_type, args.host)
    
    if success:
        # 결과 분석
        analyze_load_test_results(args.test_type)
    
    return success


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
