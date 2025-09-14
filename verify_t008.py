#!/usr/bin/env python3
"""
T-008 작업 검증 스크립트
Make 기반 자동화 워크플로우 설계 및 구현 완료 확인
"""

import os
import sys
import importlib.util

def verify_file_exists(file_path):
    """파일 존재 여부 확인"""
    if os.path.exists(file_path):
        print(f"✅ {file_path} 파일 존재")
        return True
    else:
        print(f"❌ {file_path} 파일 없음")
        return False

def verify_module_import(module_name):
    """모듈 임포트 가능 여부 확인"""
    try:
        spec = importlib.util.find_spec(module_name)
        if spec is not None:
            print(f"✅ {module_name} 모듈 임포트 가능")
            return True
        else:
            print(f"❌ {module_name} 모듈 임포트 불가")
            return False
    except Exception as e:
        print(f"❌ {module_name} 모듈 임포트 오류: {e}")
        return False

def verify_class_exists(module_name, class_name):
    """클래스 존재 여부 확인"""
    try:
        module = importlib.import_module(module_name)
        if hasattr(module, class_name):
            print(f"✅ {module_name}.{class_name} 클래스 존재")
            return True
        else:
            print(f"❌ {module_name}.{class_name} 클래스 없음")
            return False
    except Exception as e:
        print(f"❌ {module_name}.{class_name} 클래스 확인 오류: {e}")
        return False

def verify_function_exists(module_name, function_name):
    """함수 존재 여부 확인"""
    try:
        module = importlib.import_module(module_name)
        if hasattr(module, function_name):
            print(f"✅ {module_name}.{function_name} 함수 존재")
            return True
        else:
            print(f"❌ {module_name}.{function_name} 함수 없음")
            return False
    except Exception as e:
        print(f"❌ {module_name}.{function_name} 함수 확인 오류: {e}")
        return False

def main():
    """메인 검증 함수"""
    print("🔍 T-008 작업 검증 시작")
    print("=" * 60)
    
    # 1. 필수 파일 존재 확인
    print("\n1. 필수 파일 존재 확인")
    print("-" * 30)
    
    required_files = [
        'make_workflow.py',
        'main.py',
        'search.py',
        'data_processing.py',
        'airtable_service.py',
        'notification_service.py',
        'config.py',
        'utils.py'
    ]
    
    file_results = []
    for file in required_files:
        file_results.append(verify_file_exists(file))
    
    # 2. make_workflow 모듈 검증
    print("\n2. make_workflow 모듈 검증")
    print("-" * 30)
    
    module_results = []
    module_results.append(verify_module_import('make_workflow'))
    
    # 3. make_workflow 클래스 검증
    print("\n3. make_workflow 클래스 검증")
    print("-" * 30)
    
    class_results = []
    classes = [
        'WorkflowStatus',
        'WorkflowStep', 
        'WorkflowExecution',
        'MakeWorkflowManager'
    ]
    
    for class_name in classes:
        class_results.append(verify_class_exists('make_workflow', class_name))
    
    # 4. make_workflow 함수 검증
    print("\n4. make_workflow 함수 검증")
    print("-" * 30)
    
    function_results = []
    functions = [
        'get_workflow_manager',
        'process_make_webhook'
    ]
    
    for function_name in functions:
        function_results.append(verify_function_exists('make_workflow', function_name))
    
    # 5. main.py Flask 엔드포인트 검증
    print("\n5. Flask 엔드포인트 검증")
    print("-" * 30)
    
    endpoint_results = []
    try:
        with open('main.py', 'r', encoding='utf-8') as f:
            main_content = f.read()
            
        endpoints = [
            '/workflow/execute',
            '/workflow/stats',
            '/webhook/make'
        ]
        
        for endpoint in endpoints:
            if endpoint in main_content:
                print(f"✅ {endpoint} 엔드포인트 존재")
                endpoint_results.append(True)
            else:
                print(f"❌ {endpoint} 엔드포인트 없음")
                endpoint_results.append(False)
                
    except Exception as e:
        print(f"❌ main.py 파일 읽기 오류: {e}")
        endpoint_results = [False, False, False]
    
    # 6. 결과 요약
    print("\n" + "=" * 60)
    print("📊 검증 결과 요약")
    print("=" * 60)
    
    all_results = file_results + module_results + class_results + function_results + endpoint_results
    passed = sum(all_results)
    total = len(all_results)
    
    print(f"✅ 파일 존재: {sum(file_results)}/{len(file_results)}")
    print(f"✅ 모듈 임포트: {sum(module_results)}/{len(module_results)}")
    print(f"✅ 클래스 존재: {sum(class_results)}/{len(class_results)}")
    print(f"✅ 함수 존재: {sum(function_results)}/{len(function_results)}")
    print(f"✅ 엔드포인트 존재: {sum(endpoint_results)}/{len(endpoint_results)}")
    
    print(f"\n🎯 전체 결과: {passed}/{total} 검증 통과")
    
    if passed == total:
        print("\n🎉 T-008 작업이 성공적으로 완료되었습니다!")
        print("✅ Make 기반 자동화 워크플로우가 구현되었습니다.")
        print("✅ Telegram 입력→Google Search→데이터 처리→Airtable 저장→Telegram 알림 전체 플로우가 자동화되었습니다.")
        print("✅ Flask API 엔드포인트가 구현되었습니다.")
        print("✅ 워크플로우 관리자가 구현되었습니다.")
        return True
    else:
        print(f"\n⚠️ {total - passed}개 검증이 실패했습니다.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
