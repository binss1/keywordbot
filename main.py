"""
Main entry point for Keyword Bot Project
키워드 기반 정보 수집·요약·알림 서비스의 메인 진입점
"""

import logging
import asyncio
import threading
from flask import Flask, request, jsonify
from config import Config, setup_environment
from notification import start_telegram_bot, stop_telegram_bot, telegram_bot
from search import search_keyword, get_search_quota_info
from data_processing import process_search_results, clean_search_results
from notification_service import get_notification_service
from airtable_service import get_airtable_service
from make_workflow import get_workflow_manager, process_make_webhook

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Set up environment
if not setup_environment():
    logger.error("Failed to set up environment. Please check your configuration.")
    exit(1)


@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint for Google Cloud Run
    
    Returns:
        JSON response with health status
    """
    return jsonify({
        'status': 'healthy',
        'service': 'keyword-bot',
        'version': '1.0.0'
    }), 200


@app.route('/process_data', methods=['POST'])
async def process_data():
    """
    Main data processing endpoint for Make workflow integration
    
    Expected JSON payload:
    {
        "keyword": "search keyword",
        "date_range": "YYYYMMDD~YYYYMMDD",
        "max_results": 10
    }
    
    Returns:
        JSON response with processed data
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate required fields
        required_fields = ['keyword']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return jsonify({
                'error': f'Missing required fields: {", ".join(missing_fields)}'
            }), 400
        
        # Extract parameters
        keyword = data.get('keyword')
        date_range = data.get('date_range', '')
        max_results = data.get('max_results', Config.MAX_SEARCH_RESULTS)
        
        logger.info(f"Processing data for keyword: {keyword}")
        
        # Execute search
        search_result = search_keyword(keyword, date_range, max_results)
        
        if search_result.get('success'):
            # Clean and process search results
            raw_results = search_result.get('results', [])
            cleaned_results = clean_search_results(raw_results)
            
            # Process results with duplicate filtering
            processed_result = await process_search_results(
                cleaned_results, 
                keyword, 
                date_range, 
                save_to_airtable=True
            )
            
            return jsonify({
                'status': 'success',
                'keyword': keyword,
                'date_range': date_range,
                'max_results': max_results,
                'total_results': search_result.get('total_results', 0),
                'new_results': processed_result.get('new_results', []),
                'duplicate_results': processed_result.get('duplicate_results', []),
                'saved_count': processed_result.get('saved_count', 0),
                'search_time': search_result.get('search_time'),
                'processing_time': float(processed_result.get('processing_time', 0))
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'keyword': keyword,
                'error': search_result.get('message', 'Search failed')
            }), 500
        
    except Exception as e:
        logger.error(f"Error processing data: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/search', methods=['POST'])
def search_endpoint():
    """
    Direct search endpoint for external API calls
    
    Expected JSON payload:
    {
        "keyword": "search keyword",
        "date_range": "YYYYMMDD~YYYYMMDD or N일",
        "max_results": 10
    }
    
    Returns:
        JSON response with search results
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        keyword = data.get('keyword', '').strip()
        if not keyword:
            return jsonify({'error': 'Keyword is required'}), 400
        
        date_range = data.get('date_range', '')
        max_results = data.get('max_results', Config.MAX_SEARCH_RESULTS)
        
        logger.info(f"Search request: keyword='{keyword}', date_range='{date_range}'")
        
        # Execute search
        search_result = search_keyword(keyword, date_range, max_results)
        
        return jsonify(search_result), 200 if search_result.get('success') else 500
        
    except Exception as e:
        logger.error(f"Error in search endpoint: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/search/quota', methods=['GET'])
def search_quota():
    """
    Get search API quota information
    
    Returns:
        JSON response with quota information
    """
    try:
        quota_info = get_search_quota_info()
        return jsonify({
            'status': 'success',
            'quota_info': quota_info
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting quota info: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/webhook/make', methods=['POST'])
async def make_webhook():
    """
    Webhook endpoint for Make workflow integration
    
    Expected JSON payload:
    {
        "keyword": "search keyword",
        "date_range": "YYYYMMDD~YYYYMMDD",
        "max_results": 10,
        "chat_id": "telegram_chat_id"
    }
    
    Returns:
        JSON response for Make workflow
    """
    try:
        data = request.get_json()
        logger.info(f"Received webhook from Make: {data}")
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Make 웹훅 처리
        result = await process_make_webhook(data)
        
        if result.get('success'):
            return jsonify(result), 200
        else:
            return jsonify(result), 500
        
    except Exception as e:
        logger.error(f"Error processing Make webhook: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/workflow/stats', methods=['GET'])
def workflow_stats():
    """
    워크플로우 통계 조회
    
    Returns:
        JSON response with workflow statistics
    """
    try:
        workflow_manager = get_workflow_manager()
        stats = workflow_manager.get_stats()
        active_executions = workflow_manager.get_active_executions()
        
        return jsonify({
            'status': 'success',
            'stats': stats,
            'active_executions': active_executions
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting workflow stats: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/workflow/execute', methods=['POST'])
async def execute_workflow():
    """
    워크플로우 수동 실행
    
    Expected JSON payload:
    {
        "keyword": "search keyword",
        "date_range": "YYYYMMDD~YYYYMMDD",
        "max_results": 10,
        "chat_id": "telegram_chat_id"
    }
    
    Returns:
        JSON response with workflow execution result
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # 필수 필드 검증
        required_fields = ['keyword']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return jsonify({
                'error': f'Missing required fields: {", ".join(missing_fields)}'
            }), 400
        
        # 파라미터 추출
        keyword = data.get('keyword')
        date_range = data.get('date_range', '')
        max_results = data.get('max_results', 10)
        chat_id = data.get('chat_id', '')
        
        logger.info(f"Manual workflow execution for keyword: {keyword}")
        
        # 워크플로우 실행
        workflow_manager = get_workflow_manager()
        result = await workflow_manager.execute_full_workflow(
            keyword, date_range, max_results, chat_id
        )
        
        if result.get('success'):
            return jsonify(result), 200
        else:
            return jsonify(result), 500
        
    except Exception as e:
        logger.error(f"Error executing workflow: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/telegram/webhook', methods=['POST'])
def telegram_webhook():
    """
    Telegram webhook endpoint for receiving updates
    
    Returns:
        JSON response for Telegram
    """
    try:
        data = request.get_json()
        logger.info(f"Received Telegram webhook: {data}")
        
        # TODO: Implement Telegram webhook processing in Phase 2
        # For now, just acknowledge receipt
        response = {
            'status': 'received',
            'message': 'Telegram webhook endpoint is ready.'
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Error processing Telegram webhook: {e}")
        return jsonify({'error': 'Internal server error'}), 500


def run_telegram_bot():
    """텔레그램 봇을 별도 스레드에서 실행"""
    try:
        asyncio.run(start_telegram_bot())
    except Exception as e:
        logger.error(f"Telegram bot error: {e}")


if __name__ == '__main__':
    # 텔레그램 봇이 설정되어 있는 경우 별도 스레드에서 실행
    if Config.TELEGRAM_BOT_TOKEN:
        logger.info("Starting Telegram bot in separate thread...")
        bot_thread = threading.Thread(target=run_telegram_bot, daemon=True)
        bot_thread.start()
    else:
        logger.warning("Telegram bot token not configured. Bot will not start.")
    
    # Flask 앱 실행
    logger.info(f"Starting Flask app on {Config.HOST}:{Config.PORT}")
    app.run(
        debug=Config.DEBUG,
        host=Config.HOST,
        port=Config.PORT
    )
