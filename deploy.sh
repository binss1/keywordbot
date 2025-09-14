#!/bin/bash
# 키워드봇 배포 스크립트
# T-010 작업: Google Cloud Run 기반 배포 환경 구축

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
PROJECT_ID=""
SERVICE_NAME="keywordbot"
REGION="asia-northeast3"
IMAGE_NAME="gcr.io/$PROJECT_ID/$SERVICE_NAME"
MEMORY="1Gi"
CPU="1"
MAX_INSTANCES="10"
PORT="8080"

# 도움말 함수
show_help() {
    echo "키워드봇 배포 스크립트"
    echo ""
    echo "사용법: $0 [옵션]"
    echo ""
    echo "옵션:"
    echo "  -p, --project-id PROJECT_ID    Google Cloud 프로젝트 ID (필수)"
    echo "  -s, --service-name NAME        서비스 이름 (기본값: keywordbot)"
    echo "  -r, --region REGION           배포 지역 (기본값: asia-northeast3)"
    echo "  -m, --memory MEMORY           메모리 할당 (기본값: 1Gi)"
    echo "  -c, --cpu CPU                 CPU 할당 (기본값: 1)"
    echo "  -i, --max-instances NUM       최대 인스턴스 수 (기본값: 10)"
    echo "  --test-only                   테스트만 실행 (배포하지 않음)"
    echo "  --build-only                  빌드만 실행 (배포하지 않음)"
    echo "  -h, --help                    이 도움말 표시"
    echo ""
    echo "예시:"
    echo "  $0 -p my-project-id"
    echo "  $0 -p my-project-id --test-only"
    echo "  $0 -p my-project-id --build-only"
}

# 명령행 인수 파싱
TEST_ONLY=false
BUILD_ONLY=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--project-id)
            PROJECT_ID="$2"
            shift 2
            ;;
        -s|--service-name)
            SERVICE_NAME="$2"
            shift 2
            ;;
        -r|--region)
            REGION="$2"
            shift 2
            ;;
        -m|--memory)
            MEMORY="$2"
            shift 2
            ;;
        -c|--cpu)
            CPU="$2"
            shift 2
            ;;
        -i|--max-instances)
            MAX_INSTANCES="$2"
            shift 2
            ;;
        --test-only)
            TEST_ONLY=true
            shift
            ;;
        --build-only)
            BUILD_ONLY=true
            shift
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

# 필수 인수 확인
if [[ -z "$PROJECT_ID" ]]; then
    log_error "프로젝트 ID가 필요합니다. -p 옵션을 사용하세요."
    show_help
    exit 1
fi

# 이미지 이름 업데이트
IMAGE_NAME="gcr.io/$PROJECT_ID/$SERVICE_NAME"

log_info "배포 설정:"
log_info "  프로젝트 ID: $PROJECT_ID"
log_info "  서비스 이름: $SERVICE_NAME"
log_info "  지역: $REGION"
log_info "  이미지: $IMAGE_NAME"
log_info "  메모리: $MEMORY"
log_info "  CPU: $CPU"
log_info "  최대 인스턴스: $MAX_INSTANCES"

# Google Cloud SDK 설치 확인
check_gcloud() {
    if ! command -v gcloud &> /dev/null; then
        log_error "Google Cloud SDK가 설치되지 않았습니다."
        log_info "설치 방법: https://cloud.google.com/sdk/docs/install"
        exit 1
    fi
    log_success "Google Cloud SDK 확인 완료"
}

# Docker 설치 확인
check_docker() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker가 설치되지 않았습니다."
        log_info "설치 방법: https://docs.docker.com/get-docker/"
        exit 1
    fi
    log_success "Docker 확인 완료"
}

# Python 의존성 확인
check_dependencies() {
    log_info "Python 의존성 확인 중..."
    
    if [[ ! -f "requirements.txt" ]]; then
        log_error "requirements.txt 파일을 찾을 수 없습니다."
        exit 1
    fi
    
    # 주요 패키지 확인
    python -c "import flask, requests, telegram" 2>/dev/null || {
        log_warning "일부 Python 패키지가 설치되지 않았습니다."
        log_info "pip install -r requirements.txt를 실행하세요."
    }
    
    log_success "Python 의존성 확인 완료"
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

# 보안 스캔 실행
run_security_scan() {
    log_info "보안 스캔 실행 중..."
    
    if [[ ! -f "security_scanner.py" ]]; then
        log_warning "security_scanner.py 파일을 찾을 수 없습니다. 보안 스캔을 건너뜁니다."
        return 0
    fi
    
    if python security_scanner.py --output security_report.txt; then
        log_success "보안 스캔 완료"
    else
        log_warning "보안 스캔에서 이슈가 발견되었습니다. security_report.txt를 확인하세요."
    fi
}

# Docker 이미지 빌드
build_image() {
    log_info "Docker 이미지 빌드 중..."
    
    if [[ ! -f "Dockerfile" ]]; then
        log_error "Dockerfile을 찾을 수 없습니다."
        exit 1
    fi
    
    # Docker 이미지 빌드
    docker build -t "$IMAGE_NAME" . || {
        log_error "Docker 이미지 빌드 실패"
        exit 1
    }
    
    log_success "Docker 이미지 빌드 완료: $IMAGE_NAME"
}

# Docker 이미지 푸시
push_image() {
    log_info "Docker 이미지 푸시 중..."
    
    # Google Container Registry 인증
    gcloud auth configure-docker --quiet || {
        log_error "Docker 인증 실패"
        exit 1
    }
    
    # 이미지 푸시
    docker push "$IMAGE_NAME" || {
        log_error "Docker 이미지 푸시 실패"
        exit 1
    }
    
    log_success "Docker 이미지 푸시 완료"
}

# Google Cloud Run 배포
deploy_service() {
    log_info "Google Cloud Run에 배포 중..."
    
    # 서비스 배포
    gcloud run deploy "$SERVICE_NAME" \
        --image "$IMAGE_NAME" \
        --region "$REGION" \
        --platform managed \
        --allow-unauthenticated \
        --port "$PORT" \
        --memory "$MEMORY" \
        --cpu "$CPU" \
        --max-instances "$MAX_INSTANCES" \
        --set-env-vars "GOOGLE_CUSTOM_SEARCH_ENGINE_ID=904df84d72cb94895" \
        --quiet || {
        log_error "Google Cloud Run 배포 실패"
        exit 1
    }
    
    log_success "Google Cloud Run 배포 완료"
}

# 헬스 체크 실행
health_check() {
    log_info "헬스 체크 실행 중..."
    
    # 서비스 URL 가져오기
    SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" --region="$REGION" --format='value(status.url)')
    
    if [[ -z "$SERVICE_URL" ]]; then
        log_error "서비스 URL을 가져올 수 없습니다."
        exit 1
    fi
    
    log_info "서비스 URL: $SERVICE_URL"
    
    # 헬스 체크 실행 (최대 5회 시도)
    for i in {1..5}; do
        log_info "헬스 체크 시도 $i/5..."
        
        if curl -f -s "$SERVICE_URL/health" > /dev/null; then
            log_success "헬스 체크 통과"
            log_success "배포 완료! 서비스 URL: $SERVICE_URL"
            return 0
        fi
        
        log_warning "헬스 체크 실패, 10초 후 재시도..."
        sleep 10
    done
    
    log_error "헬스 체크 실패 (5회 시도 후)"
    exit 1
}

# 메인 실행 함수
main() {
    log_info "키워드봇 배포 시작"
    
    # 사전 검사
    check_gcloud
    check_docker
    check_dependencies
    
    # 테스트 실행
    run_tests
    run_security_scan
    
    if [[ "$TEST_ONLY" == true ]]; then
        log_success "테스트만 실행 완료"
        exit 0
    fi
    
    # 빌드 및 배포
    build_image
    
    if [[ "$BUILD_ONLY" == true ]]; then
        log_success "빌드만 실행 완료"
        exit 0
    fi
    
    push_image
    deploy_service
    health_check
    
    log_success "키워드봇 배포 완료!"
}

# 스크립트 실행
main "$@"
