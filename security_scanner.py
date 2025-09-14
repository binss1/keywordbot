#!/usr/bin/env python3
"""
보안 스캔 툴
T-009 작업: 키 노출 여부 검증 및 보안 취약점 스캔
"""

import os
import re
import logging
from typing import List, Dict, Any, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class SecurityScanner:
    """보안 스캐너 클래스"""
    
    def __init__(self, project_root: str = "."):
        """보안 스캐너 초기화"""
        self.project_root = Path(project_root)
        self.vulnerabilities = []
        self.secrets_found = []
        
        # 민감한 정보 패턴 정의
        self.secret_patterns = {
            'google_api_key': [
                r'AIza[0-9A-Za-z_-]{35}',  # Google API Key
                r'AIzaSy[0-9A-Za-z_-]{33}'  # Google API Key (새 형식)
            ],
            'telegram_bot_token': [
                r'\d{8,10}:[A-Za-z0-9_-]{35}',  # Telegram Bot Token
                r'bot\d+:[A-Za-z0-9_-]{35}'     # Telegram Bot Token (bot prefix)
            ],
            'airtable_api_key': [
                r'pat[0-9A-Za-z_-]{14}',  # Airtable Personal Access Token
                r'key[0-9A-Za-z_-]{14}'   # Airtable API Key
            ],
            'aws_access_key': [
                r'AKIA[0-9A-Z]{16}',  # AWS Access Key ID
                r'AKIAIOSFODNN7EXAMPLE'  # AWS 예시 키
            ],
            'aws_secret_key': [
                r'[0-9a-zA-Z/+]{40}',  # AWS Secret Access Key
                r'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY'  # AWS 예시 시크릿
            ],
            'github_token': [
                r'ghp_[0-9A-Za-z]{36}',  # GitHub Personal Access Token
                r'gho_[0-9A-Za-z]{36}',  # GitHub OAuth Token
                r'ghu_[0-9A-Za-z]{36}',  # GitHub User Token
                r'ghs_[0-9A-Za-z]{36}',  # GitHub Server Token
                r'ghr_[0-9A-Za-z]{36}'   # GitHub Refresh Token
            ],
            'slack_token': [
                r'xoxb-[0-9]{11}-[0-9]{11}-[0-9A-Za-z]{24}',  # Slack Bot Token
                r'xoxp-[0-9]{11}-[0-9]{11}-[0-9A-Za-z]{24}',  # Slack User Token
                r'xoxa-[0-9]{11}-[0-9]{11}-[0-9A-Za-z]{24}',  # Slack App Token
                r'xoxr-[0-9]{11}-[0-9]{11}-[0-9A-Za-z]{24}'   # Slack Refresh Token
            ],
            'database_url': [
                r'mongodb://[^\\s]+',  # MongoDB URL
                r'mysql://[^\\s]+',    # MySQL URL
                r'postgresql://[^\\s]+',  # PostgreSQL URL
                r'redis://[^\\s]+'     # Redis URL
            ],
            'jwt_secret': [
                r'eyJ[0-9A-Za-z_-]+\\.[0-9A-Za-z_-]+\\.[0-9A-Za-z_-]+',  # JWT Token
                r'jwt_secret[\\s]*=[\\s]*["\'][^"\']+["\']'  # JWT Secret 변수
            ]
        }
        
        # 제외할 파일/디렉토리 패턴
        self.exclude_patterns = [
            r'\\.git/',
            r'\\.venv/',
            r'\\venv/',
            r'\\__pycache__/',
            r'\\.pytest_cache/',
            r'\\.coverage',
            r'\\.env$',
            r'\\.env\\.example$',
            r'\\node_modules/',
            r'\\.DS_Store',
            r'\\*.pyc$',
            r'\\*.pyo$',
            r'\\*.log$',
            r'\\*.tmp$'
        ]
        
        # 허용할 파일 확장자
        self.allowed_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h',
            '.cs', '.php', '.rb', '.go', '.rs', '.swift', '.kt', '.scala',
            '.sh', '.bash', '.zsh', '.fish', '.ps1', '.bat', '.cmd',
            '.json', '.yaml', '.yml', '.xml', '.html', '.htm', '.css',
            '.md', '.txt', '.conf', '.config', '.ini', '.cfg'
        }
    
    def scan_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """단일 파일 스캔"""
        findings = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                for secret_type, patterns in self.secret_patterns.items():
                    for pattern in patterns:
                        matches = re.finditer(pattern, line, re.IGNORECASE)
                        for match in matches:
                            # 환경 변수나 설정 파일에서의 사용은 허용
                            if self._is_allowed_context(line):
                                continue
                            
                            finding = {
                                'type': 'secret_exposure',
                                'severity': 'high',
                                'secret_type': secret_type,
                                'file': str(file_path.relative_to(self.project_root)),
                                'line': line_num,
                                'content': line.strip(),
                                'match': match.group(),
                                'description': f'{secret_type} detected in {file_path.name}'
                            }
                            findings.append(finding)
                            self.secrets_found.append(finding)
            
            # 추가 보안 취약점 검사
            findings.extend(self._check_security_vulnerabilities(file_path, content, lines))
            
        except Exception as e:
            logger.warning(f"Could not scan file {file_path}: {e}")
        
        return findings
    
    def _is_allowed_context(self, line: str) -> bool:
        """허용된 컨텍스트인지 확인"""
        allowed_contexts = [
            'os.getenv',
            'os.environ',
            'process.env',
            'getenv',
            'environment',
            'config',
            'example',
            'template',
            'placeholder',
            'your_',
            'replace_with',
            'TODO',
            'FIXME',
            'XXX'
        ]
        
        line_lower = line.lower()
        return any(context in line_lower for context in allowed_contexts)
    
    def _check_security_vulnerabilities(self, file_path: Path, content: str, lines: List[str]) -> List[Dict[str, Any]]:
        """보안 취약점 검사"""
        findings = []
        
        # SQL 인젝션 취약점 검사
        sql_patterns = [
            r'execute\\s*\\(\\s*["\'][^"\']*\\+[^"\']*["\']',  # 문자열 연결을 통한 SQL
            r'query\\s*\\(\\s*["\'][^"\']*\\+[^"\']*["\']',    # 문자열 연결을 통한 쿼리
            r'cursor\\.execute\\s*\\(\\s*["\'][^"\']*%s[^"\']*["\']'  # 직접적인 %s 사용
        ]
        
        for line_num, line in enumerate(lines, 1):
            for pattern in sql_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    finding = {
                        'type': 'sql_injection',
                        'severity': 'high',
                        'file': str(file_path.relative_to(self.project_root)),
                        'line': line_num,
                        'content': line.strip(),
                        'description': 'Potential SQL injection vulnerability'
                    }
                    findings.append(finding)
        
        # 하드코딩된 비밀번호 검사
        password_patterns = [
            r'password\\s*=\\s*["\'][^"\']{3,}["\']',
            r'passwd\\s*=\\s*["\'][^"\']{3,}["\']',
            r'pwd\\s*=\\s*["\'][^"\']{3,}["\']'
        ]
        
        for line_num, line in enumerate(lines, 1):
            for pattern in password_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    if not self._is_allowed_context(line):
                        finding = {
                            'type': 'hardcoded_password',
                            'severity': 'medium',
                            'file': str(file_path.relative_to(self.project_root)),
                            'line': line_num,
                            'content': line.strip(),
                            'description': 'Potential hardcoded password'
                        }
                        findings.append(finding)
        
        # 디버그 정보 노출 검사
        debug_patterns = [
            r'console\\.log\\s*\\([^)]*\\)',
            r'print\\s*\\([^)]*\\)',
            r'\\bdebugger\\b',
            r'var_dump\\s*\\([^)]*\\)',
            r'dd\\s*\\([^)]*\\)'
        ]
        
        for line_num, line in enumerate(lines, 1):
            for pattern in debug_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    finding = {
                        'type': 'debug_info',
                        'severity': 'low',
                        'file': str(file_path.relative_to(self.project_root)),
                        'line': line_num,
                        'content': line.strip(),
                        'description': 'Debug information may be exposed'
                    }
                    findings.append(finding)
        
        return findings
    
    def should_scan_file(self, file_path: Path) -> bool:
        """파일 스캔 여부 결정"""
        # 제외 패턴 확인
        file_str = str(file_path)
        for pattern in self.exclude_patterns:
            if re.search(pattern, file_str, re.IGNORECASE):
                return False
        
        # 확장자 확인
        if file_path.suffix not in self.allowed_extensions:
            return False
        
        return True
    
    def scan_project(self) -> Dict[str, Any]:
        """전체 프로젝트 스캔"""
        print("🔍 보안 스캔 시작...")
        
        all_findings = []
        scanned_files = 0
        
        # 프로젝트 루트에서 모든 파일 스캔
        for file_path in self.project_root.rglob('*'):
            if file_path.is_file() and self.should_scan_file(file_path):
                findings = self.scan_file(file_path)
                all_findings.extend(findings)
                scanned_files += 1
        
        # 심각도별 분류
        findings_by_severity = {
            'high': [],
            'medium': [],
            'low': []
        }
        
        for finding in all_findings:
            severity = finding.get('severity', 'low')
            findings_by_severity[severity].append(finding)
        
        # 결과 요약
        result = {
            'total_files_scanned': scanned_files,
            'total_findings': len(all_findings),
            'findings_by_severity': findings_by_severity,
            'secrets_found': len(self.secrets_found),
            'vulnerabilities': all_findings
        }
        
        return result
    
    def generate_report(self, scan_result: Dict[str, Any]) -> str:
        """스캔 결과 보고서 생성"""
        report = []
        report.append("=" * 80)
        report.append("🔒 보안 스캔 보고서")
        report.append("=" * 80)
        report.append(f"📅 스캔 시간: {os.popen('date').read().strip()}")
        report.append(f"📁 스캔된 파일 수: {scan_result['total_files_scanned']}")
        report.append(f"🔍 총 발견된 이슈: {scan_result['total_findings']}")
        report.append(f"🔑 발견된 비밀: {scan_result['secrets_found']}")
        report.append("")
        
        # 심각도별 요약
        for severity in ['high', 'medium', 'low']:
            count = len(scan_result['findings_by_severity'][severity])
            if count > 0:
                emoji = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}[severity]
                report.append(f"{emoji} {severity.upper()} 심각도: {count}개")
        
        report.append("")
        
        # 상세 결과
        if scan_result['vulnerabilities']:
            report.append("📋 상세 결과:")
            report.append("-" * 80)
            
            for finding in scan_result['vulnerabilities']:
                report.append(f"🔍 {finding['type'].upper()}")
                report.append(f"   📁 파일: {finding['file']}:{finding['line']}")
                report.append(f"   📝 내용: {finding['content']}")
                report.append(f"   📄 설명: {finding['description']}")
                report.append("")
        else:
            report.append("✅ 보안 이슈가 발견되지 않았습니다!")
        
        return "\\n".join(report)


def main():
    """메인 함수"""
    import argparse
    
    parser = argparse.ArgumentParser(description='보안 스캔 툴')
    parser.add_argument('--path', default='.', help='스캔할 프로젝트 경로')
    parser.add_argument('--output', help='보고서 출력 파일')
    parser.add_argument('--verbose', action='store_true', help='상세 출력')
    
    args = parser.parse_args()
    
    # 로깅 설정
    if args.verbose:
        logging.basicConfig(level=logging.INFO)
    
    # 보안 스캔 실행
    scanner = SecurityScanner(args.path)
    scan_result = scanner.scan_project()
    
    # 보고서 생성
    report = scanner.generate_report(scan_result)
    
    # 결과 출력
    print(report)
    
    # 파일로 저장
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\\n📄 보고서가 {args.output}에 저장되었습니다.")
    
    # 종료 코드 설정
    high_severity_count = len(scan_result['findings_by_severity']['high'])
    if high_severity_count > 0:
        print(f"\\n⚠️ {high_severity_count}개의 높은 심각도 이슈가 발견되었습니다.")
        return 1
    else:
        print("\\n✅ 높은 심각도 이슈가 발견되지 않았습니다.")
        return 0


if __name__ == "__main__":
    exit(main())
