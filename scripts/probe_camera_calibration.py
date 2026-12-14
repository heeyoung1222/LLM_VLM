"""Separate fixed camera-recognition calibration; preserves initial probe results."""
from pathlib import Path
import probe_icon_swap as probe
probe.DIRECTORY = Path(__file__).resolve().parents[1] / 'evaluation/camera-calibration'
probe.SYSTEM = ('이미지에서 카메라 모양 아이콘이 있는 버튼의 라벨을 고른다. A 또는 B이다. '
                '이미지가 없거나 식별할 수 없으면 unknown이다. '
                'JSON {"target":"A"} 또는 {"target":"B"} 또는 {"target":"unknown"}만 반환한다.')
probe.USER = '카메라 모양 아이콘은 A와 B 중 어디에 있는가? OCR: 프로필 편집, 사용자, A, B.'
probe.eligibility = lambda rows: False
if __name__ == '__main__':
    probe.main()
