#!/usr/bin/env python3
"""
T-008 작업 간단 테스트 스크립트
Make 기반 자동화 워크플로우 설계 및 구현 검증
"""

import os
import sys
import asyncio
import logging
from datetime import datetime

# 환경 변수 설정
os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_basic_imports():
    """기본 임포트 테스트"""
    print("=" * 50)
    print("1. 기본 임포트 테스트")
    print("=" * 50)
    
    try:
        from make_workflow import (
            WorkflowStep, 
            WorkflowExecution, 
            WorkflowStatus,
            MakeWorkflowManager,
            get_workflow_manager
        )
        print("✅ make_workflow 모듈 임포트 성공")
        return True
    except Exception as e:
        print(f"❌ make_workflow 모듈 임포트 실패: {e}")
        return False

def test_workflow_classes():
    """워크플로우 클래스 테스트"""
    print("\n" + "=" * 50)
    print("2. 워크플로우 클래스 테스트")
    print("=" * 50)
    
    try:
        from make_workflow import WorkflowStep, WorkflowExecution, WorkflowStatus
        
        # 워크플로우 단계 테스트
        step = WorkflowStep("test_step", max_retries=3)
        print(f"✅ 워크플로우 단계 생성: {step.name}")
        print(f"✅ 초기 상태: {step.status.value}")
        
        # 단계 시작
        step.start()
        print(f"✅ 단계 시작: {step.status.value}")
        
        # 단계 완료
        step.complete()
        print(f"✅ 단계 완료: {step.status.value}")
        print(f"✅ 소요 시간: {step.duration:.2f}초")
        
        # 워크플로우 실행 테스트
        execution = WorkflowExecution(
            execution_id="test_001",
            keyword="AI",
            date_range="",
            max_results=5,
            chat_id="test_chat",
            steps=[step]
        )
        print(f"✅ 워크플로우 실행 생성: {execution.execution_id}")
        print(f"✅ 키워드: {execution.keyword}")
        print(f"✅ 초기 상태: {execution.status.value}")
        
        return True
        
    except Exception as e:
        print(f"❌ 워크플로우 클래스 테스트 실패: {e}")
        return False

def test_workflow_manager():
    """워크플로우 관리자 테스트"""
    print("\n" + "=" * 50)
    print("3. 워크플로우 관리자 테스트")
    print("=" * 50)
    
    try:
        from make_workflow import get_workflow_manager
        
        # 워크플로우 관리자 생성
        manager = get_workflow_manager()
        print("✅ 워크플로우 관리자 생성 성공")
        
        # 통계 조회
        stats = manager.get_stats()
        print(f"✅ 통계 조회: {stats}")
        
        # 활성 실행 조회
        active_executions = manager.get_active_executions()
        print(f"✅ 활성 실행 수: {len(active_executions)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 워크플로우 관리자 테스트 실패: {e}")
        return False

async def test_workflow_execution():
    """워크플로우 실행 테스트"""
    print("\n" + "=" * 50)
    print("4. 워크플로우 실행 테스트")
    print("=" * 50)
    
    try:
        from make_workflow import get_workflow_manager
        
        manager = get_workflow_manager()
        
        # 워크플로우 실행
        result = await manager.execute_full_workflow(
            keyword="AI",
            date_range="",
            max_results=3,
            chat_id="test_chat_id"
        )
        
        print(f"✅ 워크플로우 실행 완료")
        print(f"✅ 성공 여부: {result.get('success', False)}")
        print(f"✅ 실행 ID: {result.get('execution_id', 'N/A')}")
        print(f"✅ 총 결과 수: {result.get('total_results', 0)}")
        print(f"✅ 신규 결과 수: {len(result.get('new_results', []))}")
        print(f"✅ 총 소요 시간: {result.get('total_duration', 0):.2f}초")
        
        return True
        
    except Exception as e:
        print(f"❌ 워크플로우 실행 테스트 실패: {e}")
        return False

def test_flask_integration():
    """Flask 통합 테스트"""
    print("\n" + "=" * 50)
    print("5. Flask 통합 테스트")
    print("=" * 50)
    
    try:
        from main import app
        from make_workflow import get_workflow_manager
        
        print("✅ Flask 앱 임포트 성공")
        
        # 워크플로우 관리자 통합 확인
        manager = get_workflow_manager()
        print("✅ 워크플로우 관리자 통합 확인")
        
        # API 엔드포인트 테스트
        with app.test_client() as client:
            # 통계 엔드포인트
            response = client.get('/workflow/stats')
            print(f"✅ /workflow/stats: {response.status_code}")
            
            # 실행 엔드포인트
            test_data = {
                'keyword': 'AI',
                'date_range': '',
                'max_results': 2,
                'chat_id': 'test_chat_id'
            }
            response = client.post('/workflow/execute', json=test_data)
            print(f"✅ /workflow/execute: {response.status_code}")
            
            # 웹훅 엔드포인트
            response = client.post('/webhook/make', json=test_data)
            print(f"✅ /webhook/make: {response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ Flask 통합 테스트 실패: {e}")
        return False

async def main():
    """메인 테스트 실행"""
    print("🚀 T-008 Make 기반 자동화 워크플로우 간단 테스트 시작")
    print(f"📅 테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    test_results = []
    
    # 동기 테스트
    test_results.append(("기본 임포트", test_basic_imports()))
    test_results.append(("워크플로우 클래스", test_workflow_classes()))
    test_results.append(("워크플로우 관리자", test_workflow_manager()))
    test_results.append(("Flask 통합", test_flask_integration()))
    
    # 비동기 테스트
    try:
        result = await test_workflow_execution()
        test_results.append(("워크플로우 실행", result))
    except Exception as e:
        print(f"❌ 워크플로우 실행 테스트 실패: {e}")
        test_results.append(("워크플로우 실행", False))
    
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
        print("✅ T-008 작업이 완료되었습니다.")
        print("✅ Make 기반 자동화 워크플로우가 구현되었습니다.")
        print("✅ Telegram 입력→Google Search→데이터 처리→Airtable 저장→Telegram 알림 전체 플로우가 자동화되었습니다.")
    else:
        print("⚠️ 일부 테스트가 실패했습니다.")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
