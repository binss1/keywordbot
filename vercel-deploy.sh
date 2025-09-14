#!/bin/bash
# Vercel 배포 스크립트
# T-010 작업: Vercel 기반 배포 환경 구축

set -e  # 오류 발생 시 스크립트 종료

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 로그 함수
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 설정 변수
PROJECT_NAME="keywordbot"
ENVIRONMENT="production"

# 도움말 함수
show_help() {
    echo "키워드봇 Vercel 배포 스크립트"
    echo ""
    echo "사용법: $0 [옵션]"
    echo ""
    echo "옵션:"
    echo "  -p, --project-name NAME      프로젝트 이름 (기본값: keywordbot)"
    echo "  -e, --environment ENV        배포 환경 (기본값: production)"
    echo "  --test-only                   테스트만 실행 (배포하지 않음)"
    echo "  --preview                     프리뷰 배포 (프로덕션 배포 아님)"
    echo "  --env-file FILE              환경 변수 파일 경로"
    echo "  -h, --help                    이 도움말 표시"
    echo ""
    echo "예시:"
    echo "  $0"
    echo "  $0 --preview"
    echo "  $0 --test-only"
    echo "  $0 --env-file .env.production"
}

# 명령행 인수 파싱
TEST_ONLY=false
PREVIEW=false
ENV_FILE=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--project-name)
            PROJECT_NAME="$2"
            shift 2
            ;;
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        --test-only)
            TEST_ONLY=true
            shift
            ;;
        --preview)
            PREVIEW=true
            shift
            ;;
        --env-file)
            ENV_FILE="$2"
            shift 2
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            log_error "알 수 없는 옵션: $1"
            show_help
            exit 1
            ;;
    esac
done

log_info "Vercel 배포 설정:"
log_info "  프로젝트 이름: $PROJECT_NAME"
log_info "  환경: $ENVIRONMENT"
log_info "  프리뷰 모드: $PREVIEW"
log_info "  테스트만: $TEST_ONLY"

# Vercel CLI 설치 확인
check_vercel_cli() {
    if ! command -v vercel &> /dev/null; then
        log_error "Vercel CLI가 설치되지 않았습니다."
        log_info "설치 방법: npm install -g vercel"
        exit 1
    fi
    log_success "Vercel CLI 확인 완료"
}

# Node.js 설치 확인
check_nodejs() {
    if ! command -v node &> /dev/null; then
        log_error "Node.js가 설치되지 않았습니다."
        log_info "설치 방법: https://nodejs.org/"
        exit 1
    fi
    log_success "Node.js 확인 완료"
}

# Python 의존성 확인
check_dependencies() {
    log_info "Python 의존성 확인 중..."
    
    if [[ ! -f "requirements-vercel.txt" ]]; then
        log_error "requirements-vercel.txt 파일을 찾을 수 없습니다."
        exit 1
    fi
    
    # 주요 패키지 확인
    python -c "import flask, requests" 2>/dev/null || {
        log_warning "일부 Python 패키지가 설치되지 않았습니다."
        log_info "pip install -r requirements-vercel.txt를 실행하세요."
    }
    
    log_success "Python 의존성 확인 완료"
}

# 환경 변수 설정
setup_environment() {
    log_info "환경 변수 설정 중..."
    
    if [[ -n "$ENV_FILE" && -f "$ENV_FILE" ]]; then
        log_info "환경 변수 파일 사용: $ENV_FILE"
        
        # 환경 변수 파일에서 변수 읽기
        while IFS= read -r line; do
            # 주석과 빈 줄 건너뛰기
            if [[ ! "$line" =~ ^[[:space:]]*# ]] && [[ -n "$line" ]]; then
                export "$line"
            fi
        done < "$ENV_FILE"
    else
        log_warning "환경 변수 파일이 지정되지 않았습니다."
        log_info "필요한 환경 변수:"
        log_info "  - GOOGLE_CUSTOM_SEARCH_API_KEY"
        log_info "  - TELEGRAM_BOT_TOKEN"
        log_info "  - AIRTABLE_API_KEY"
        log_info "  - AIRTABLE_BASE_ID"
    fi
    
    # 필수 환경 변수 확인
    required_vars=(
        "GOOGLE_CUSTOM_SEARCH_API_KEY"
        "TELEGRAM_BOT_TOKEN"
        "AIRTABLE_API_KEY"
    )
    
    missing_vars=()
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            missing_vars+=("$var")
        fi
    done
    
    if [[ ${#missing_vars[@]} -gt 0 ]]; then
        log_warning "다음 환경 변수가 설정되지 않았습니다:"
        for var in "${missing_vars[@]}"; do
            log_warning "  - $var"
        done
        log_info "Vercel 대시보드에서 환경 변수를 설정하세요."
    else
        log_success "필수 환경 변수 확인 완료"
    fi
}

# 통합 테스트 실행
run_tests() {
    log_info "통합 테스트 실행 중..."
    
    if [[ ! -f "test_integration.py" ]]; then
        log_error "test_integration.py 파일을 찾을 수 없습니다."
        exit 1
    fi
    
    # 환경 변수 설정
    export GOOGLE_CUSTOM_SEARCH_ENGINE_ID="904df84d72cb94895"
    
    # 테스트 실행
    if python test_integration.py; then
        log_success "통합 테스트 통과"
    else
        log_error "통합 테스트 실패"
        exit 1
    fi
}

# Vercel 프로젝트 초기화
init_vercel_project() {
    log_info "Vercel 프로젝트 초기화 중..."
    
    # vercel.json 파일 확인
    if [[ ! -f "vercel.json" ]]; then
        log_error "vercel.json 파일을 찾을 수 없습니다."
        exit 1
    fi
    
    # API 디렉토리 확인
    if [[ ! -d "api" ]]; then
        log_error "api 디렉토리를 찾을 수 없습니다."
        exit 1
    fi
    
    log_success "Vercel 프로젝트 설정 확인 완료"
}

# Vercel 배포
deploy_to_vercel() {
    log_info "Vercel에 배포 중..."
    
    # 배포 명령어 구성
    if [[ "$PREVIEW" == true ]]; then
        log_info "프리뷰 배포 실행"
        vercel --prod=false
    else
        log_info "프로덕션 배포 실행"
        vercel --prod
    fi
    
    if [[ $? -eq 0 ]]; then
        log_success "Vercel 배포 완료"
    else
        log_error "Vercel 배포 실패"
        exit 1
    fi
}

# 배포 후 검증
verify_deployment() {
    log_info "배포 검증 중..."
    
    # 배포 URL 가져오기
    DEPLOYMENT_URL=$(vercel ls --scope="$PROJECT_NAME" | grep "$PROJECT_NAME" | head -1 | awk '{print $2}')
    
    if [[ -z "$DEPLOYMENT_URL" ]]; then
        log_warning "배포 URL을 가져올 수 없습니다."
        return 0
    fi
    
    log_info "배포 URL: $DEPLOYMENT_URL"
    
    # 헬스 체크 실행
    for i in {1..3}; do
        log_info "헬스 체크 시도 $i/3..."
        
        if curl -f -s "$DEPLOYMENT_URL/health" > /dev/null; then
            log_success "헬스 체크 통과"
            log_success "배포 완료! URL: $DEPLOYMENT_URL"
            return 0
        fi
        
        log_warning "헬스 체크 실패, 10초 후 재시도..."
        sleep 10
    done
    
    log_warning "헬스 체크 실패 (3회 시도 후)"
    return 1
}

# 환경 변수 설정 (Vercel CLI)
setup_vercel_env() {
    log_info "Vercel 환경 변수 설정 중..."
    
    # 환경 변수 파일이 있는 경우
    if [[ -n "$ENV_FILE" && -f "$ENV_FILE" ]]; then
        vercel env add < "$ENV_FILE"
        log_success "환경 변수 설정 완료"
    else
        log_warning "환경 변수 파일이 없습니다."
        log_info "Vercel 대시보드에서 수동으로 환경 변수를 설정하세요."
    fi
}

# 메인 실행 함수
main() {
    log_info "키워드봇 Vercel 배포 시작"
    
    # 사전 검사
    check_vercel_cli
    check_nodejs
    check_dependencies
    
    # 환경 설정
    setup_environment
    init_vercel_project
    
    # 테스트 실행
    run_tests
    
    if [[ "$TEST_ONLY" == true ]]; then
        log_success "테스트만 실행 완료"
        exit 0
    fi
    
    # 환경 변수 설정
    setup_vercel_env
    
    # 배포 실행
    deploy_to_vercel
    
    # 배포 검증
    verify_deployment
    
    log_success "키워드봇 Vercel 배포 완료!"
}

# 스크립트 실행
main "$@"
