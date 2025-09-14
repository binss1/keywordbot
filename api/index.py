"""
Vercel API 엔드포인트
T-010 작업: Vercel 기반 배포 환경 구축
"""

import os
import sys
import logging
from flask import Flask, request, jsonify
from datetime import datetime

# 프로젝트 루트를 Python 경로에 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 환경 변수 설정
os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Flask 앱 초기화
app = Flask(__name__)

# CORS 설정 (필요한 경우)
from flask_cors import CORS
CORS(app)

@app.route('/')
def home():
    """홈 엔드포인트"""
    return jsonify({
        'service': 'keywordbot',
        'version': '1.0.0',
        'status': 'running',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/health', methods=['GET'])
def health_check():
    """
    헬스 체크 엔드포인트
    
    Returns:
        JSON response with health status
    """
    try:
        # 기본 상태 확인
        health_status = {
            'status': 'healthy',
            'service': 'keywordbot',
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0',
            'environment': os.getenv('VERCEL_ENV', 'development')
        }
        
        # 환경 변수 확인
        required_env_vars = [
            'GOOGLE_CUSTOM_SEARCH_API_KEY',
            'TELEGRAM_BOT_TOKEN',
            'AIRTABLE_API_KEY'
        ]
        
        missing_vars = []
        for var in required_env_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            health_status['status'] = 'degraded'
            health_status['missing_env_vars'] = missing_vars
            health_status['message'] = 'Some environment variables are missing'
        else:
            health_status['message'] = 'All systems operational'
        
        return jsonify(health_status), 200
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/search', methods=['POST'])
def search_keyword():
    """
    키워드 검색 엔드포인트
    
    Returns:
        JSON response with search results
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        keyword = data.get('keyword', '').strip()
        if not keyword:
            return jsonify({
                'success': False,
                'error': 'Keyword is required'
            }), 400
        
        date_range = data.get('date_range', '')
        max_results = data.get('max_results', 10)
        
        # 검색 모듈 임포트 및 실행
        try:
            from search import search_keyword as search_func
            result = search_func(keyword, date_range, max_results)
            
            if result.get('success', False):
                return jsonify(result), 200
            else:
                return jsonify(result), 400
                
        except ImportError as e:
            logger.error(f"Search module import failed: {e}")
            return jsonify({
                'success': False,
                'error': 'Search service temporarily unavailable'
            }), 503
            
    except Exception as e:
        logger.error(f"Search endpoint error: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@app.route('/workflow/execute', methods=['POST'])
def execute_workflow():
    """
    워크플로우 실행 엔드포인트
    
    Returns:
        JSON response with workflow execution result
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        keyword = data.get('keyword', '').strip()
        if not keyword:
            return jsonify({
                'success': False,
                'error': 'Keyword is required'
            }), 400
        
        date_range = data.get('date_range', '')
        max_results = data.get('max_results', 10)
        chat_id = data.get('chat_id', '')
        
        # 워크플로우 모듈 임포트 및 실행
        try:
            from make_workflow import get_workflow_manager
            
            workflow_manager = get_workflow_manager()
            result = workflow_manager.execute_full_workflow(
                keyword=keyword,
                date_range=date_range,
                max_results=max_results,
                chat_id=chat_id
            )
            
            return jsonify(result), 200
            
        except ImportError as e:
            logger.error(f"Workflow module import failed: {e}")
            return jsonify({
                'success': False,
                'error': 'Workflow service temporarily unavailable'
            }), 503
            
    except Exception as e:
        logger.error(f"Workflow endpoint error: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@app.route('/workflow/stats', methods=['GET'])
def get_workflow_stats():
    """
    워크플로우 통계 엔드포인트
    
    Returns:
        JSON response with workflow statistics
    """
    try:
        # 워크플로우 모듈 임포트 및 실행
        try:
            from make_workflow import get_workflow_manager
            
            workflow_manager = get_workflow_manager()
            stats = workflow_manager.get_statistics()
            
            return jsonify({
                'success': True,
                'stats': stats
            }), 200
            
        except ImportError as e:
            logger.error(f"Workflow module import failed: {e}")
            return jsonify({
                'success': False,
                'error': 'Workflow service temporarily unavailable'
            }), 503
            
    except Exception as e:
        logger.error(f"Workflow stats endpoint error: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@app.route('/webhook/make', methods=['POST'])
def make_webhook():
    """
    Make 웹훅 엔드포인트
    
    Returns:
        JSON response with webhook processing result
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        # 웹훅 처리 모듈 임포트 및 실행
        try:
            from make_workflow import process_make_webhook
            
            result = process_make_webhook(data)
            
            return jsonify(result), 200
            
        except ImportError as e:
            logger.error(f"Webhook module import failed: {e}")
            return jsonify({
                'success': False,
                'error': 'Webhook service temporarily unavailable'
            }), 503
            
    except Exception as e:
        logger.error(f"Webhook endpoint error: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@app.errorhandler(404)
def not_found(error):
    """404 에러 핸들러"""
    return jsonify({
        'success': False,
        'error': 'Endpoint not found',
        'available_endpoints': [
            'GET /',
            'GET /health',
            'POST /search',
            'POST /workflow/execute',
            'GET /workflow/stats',
            'POST /webhook/make'
        ]
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """500 에러 핸들러"""
    logger.error(f"Internal server error: {error}")
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

# Vercel에서 실행될 때의 진입점
def handler(request):
    """Vercel 핸들러 함수"""
    return app(request.environ, lambda *args: None)

# 로컬 개발용
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=True)
