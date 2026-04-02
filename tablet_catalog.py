from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union


EffectKey = Union[int, str]
EffectValue = Union[int, str]
Direction = Tuple[EffectKey, EffectValue]


BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "tablets_images_cn"


@dataclass(frozen=True)
class Tablet:
    chinese_name: str
    korean_name: str
    tier: str
    directions: Tuple[Direction, ...]
    turnable: bool = False
    constraint: Optional[str] = None
    image_filename: Optional[str] = None

    @property
    def image_path(self) -> Path:
        if self.image_filename:
            return IMAGE_DIR / self.image_filename
        return IMAGE_DIR / f"{self.chinese_name}.PNG"


TABLETS: List[Tablet] = [
    Tablet("干燥", "건조", "common", ((-6, 1), (6, 1))),
    Tablet("近似", "근사", "common", ((-6, 1), (1, 1)), True),
    Tablet("骑士道", "기사도", "common", ((-13, 1),), True),
    Tablet("到来", "도래", "common", ((-12, 1), (-6, 1), (6, -1), (12, -1)), True),
    Tablet("善意", "선의", "common", ((-1, 1), (1, 1)), False, "last_row"),
    Tablet("凝视", "시선", "common", ((-7, 1), (7, -1)), True),
    Tablet("握手", "악수", "common", ((-6, 1), (6, 1)), True),
    Tablet("命运", "운명", "common", ((6, 1),)),
    Tablet("智慧", "재치", "common", ((-7, 1),), True),
    Tablet("剥削", "착취", "common", ((-1, -1), (1, 1)), True),
    Tablet("团结", "화합", "common", ((-6, -1), (-1, -1), (1, 1), (6, 1)), True),
    Tablet("欢呼", "환호", "common", ((-6, 1),)),
    Tablet("希望", "희망", "common", ((1, 1),), True),
    Tablet("竞争", "경쟁", "uncommon", ((-7, -1), (-6, -1), (6, 2)), True),
    Tablet("鼓动", "고동", "uncommon", ((-12, 2),), True),
    Tablet("激昂", "고양", "uncommon", ((1, "UNLOCK"),), True),
    Tablet("过去", "과거", "uncommon", ((-7, 1), (-6, 1), (-5, 1), (1, 1)), True),
    Tablet("未来", "미래", "uncommon", ((-7, 1), (-6, 1), (-5, 1), (-1, 1)), True),
    Tablet("分配", "분배", "uncommon", ((-6, 1), (-1, 1), (1, 1), (6, 1))),
    Tablet("三头", "삼두", "uncommon", ((-6, 1), (-1, 1), (1, 1))),
    Tablet("收获", "수확", "uncommon", ((-6, 2), (6, 2)), True),
    Tablet("双星", "쌍성", "uncommon", ((-12, 2), (12, 2)), True),
    Tablet("滋养", "양육", "uncommon", ((-7, 1), (-6, 1), (-5, 1), (6, -1), (12, -1)), True),
    Tablet("渴望", "열망", "uncommon", ((-6, 2),)),
    Tablet("聚集", "응집", "uncommon", (("ROW", -1), (-6, 3)), True),
    Tablet("入口", "입구", "uncommon", ((-7, 1), (-6, 2), (-5, 1))),
    Tablet("恶作剧", "장난", "uncommon", ((-7, 1), (-6, 1), (-5, 1), (-1, -1), (1, -1)), True),
    Tablet("堆叠", "적재", "uncommon", ((-13, 1), (-12, 1), (-7, 1), (-6, 1)), True),
    Tablet("转移", "전이", "uncommon", (("ROW", 1), ("COL", -1)), True),
    Tablet("前进", "전진", "uncommon", ((-6, 1), (-12, 1), (-18, 1)), True),
    Tablet("正义", "정의", "uncommon", (("COL", 1),), False, "first_or_last_col"),
    Tablet("准备", "준비", "uncommon", ((-7, 1), (7, 1)), True),
    Tablet("出口", "출구", "uncommon", ((5, 1), (6, 2), (7, 1))),
    Tablet("波浪", "파도", "uncommon", ((-5, 2), (-6, -1), (1, -1)), True),
    Tablet("贡品", "헌정", "uncommon", ((-7, 1), (-5, 1), (5, 1), (7, 1))),
    Tablet("名誉", "명예", "uncommon", ((-6, 2), (-13, 1)), True, None, "名誉.png"),
    Tablet("基础", "기반", "rare", (("ROW", 1),)),
    Tablet("权能", "권능", "rare", ((-6, 3),), True),
    Tablet("断绝", "단절", "rare", ((-6, 3), (-1, -1), (1, -1), (6, 3))),
    Tablet("同时性", "동시성", "rare", (("COL", 1),)),
    Tablet("誓言", "맹세", "rare", ((-12, 2), (-6, 1), (-1, 1), (1, 1), (6, 1)), True),
    Tablet("反抗", "반항", "rare", (("SLASH", 1),), True),
    Tablet("连接", "이음", "rare", ((-6, 2), (6, "UNLOCK")), True),
    Tablet("遮阳", "차양", "rare", (("BOTTOM", 1),), False, "first_row"),
    Tablet("刺", "가시", "legendary", ((-7, 1), (-6, 2), (-5, 1), (-1, 1), (1, 1), (5, 1), (6, 2), (7, 1))),
    Tablet("边界", "경계", "legendary", (("TOP", 1), ("BOTTOM", 1))),
    Tablet("光辉", "광휘", "legendary", ((-6, 2), ("ROW", 1), (6, 2)), True),
    Tablet("奇迹", "기적", "legendary", (("ROW", 1), ("COL", 1))),
    Tablet("白日梦", "백일몽", "legendary", ((-13, 1), (-11, 1), (-7, 1), (-5, 1), (5, 1), (7, 1), (11, 1), (13, 1)), True),
    Tablet("压缩", "압축", "legendary", ((-6, 3), (-12, 2), (-18, 1)), True),
    Tablet("确信", "확신", "legendary", ((-6, 5),), True),
    Tablet("款待", "환대", "legendary", ((-1, 1), (-6, 2), (-1, "UNLOCK"), (2, "UNLOCK")), False, None, "款待.png"),
    Tablet("勇气", "용기", "legendary", (("SLASH", 1), (-7, 2), (7, 2)), True, None, "勇气.png"),
    Tablet("和平", "평화", "legendary", ((-1, 3), (1, 3)), True, None, "和平.png"),
]


TABLET_BY_NAME: Dict[str, Tablet] = {tablet.chinese_name: tablet for tablet in TABLETS}


def get_tablet(name: str) -> Tablet:
    return TABLET_BY_NAME[name]


def list_tablets() -> List[Tablet]:
    return TABLETS[:]
