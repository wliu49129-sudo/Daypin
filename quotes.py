"""Offline excerpts. The date, headline and link identify the newspaper source."""

from datetime import date
from typing import NamedTuple


class Quote(NamedTuple):
    text: str
    published: str
    title: str
    url: str


QUOTES = (
    Quote(
        "梦在前方，路在脚下。",
        "2022-04-29",
        "靠奋斗扬起人生理想的风帆（人民观点）",
        "https://paper.people.com.cn/rmrbwap/html/2022-04/29/nw.D110000renmrb_20220429_1-05.htm",
    ),
    Quote(
        "微光汇聚，终成星河。",
        "2025-07-21",
        "善意在传递和反馈中放大（暖闻热评）",
        "https://paper.people.com.cn/rmrb/pc/content/202507/21/content_30089076.html",
    ),
    Quote(
        "以跬步之积，行致远之路。",
        "2026-04-03",
        "“一步一步”里的中国力量（评论员观察）",
        "https://paper.people.com.cn/rmrb/pc/content/202604/03/content_30149009.html",
    ),
    Quote(
        "求助不是软弱，而是一种勇敢。",
        "2025-11-28",
        "学会温柔地与自己相处（专家观点）",
        "https://paper.people.com.cn/rmrb/pc/content/202511/28/content_30117257.html",
    ),
    Quote(
        "青春由磨砺而出彩，人生因奋斗而升华。",
        "2025-05-28",
        "在时代发展中书写无悔青春（思想纵横）",
        "https://paper.people.com.cn/rmrb/pc/content/202505/28/content_30075753.html",
    ),
    Quote(
        "多一点耐心，慢一点来。",
        "2026-05-26",
        "只要还能进步，就有上场的理由（对话体坛名将）",
        "https://paper.people.com.cn/rmrb/pc/content/202605/26/content_30159124.html",
    ),
    Quote(
        "桃李不言，下自成蹊。",
        "2026-10-16",
        "把“帮一把”融入日常",
        "https://paper.people.com.cn/rmrb/pc/content/202610/16/content_30185980.html",
    ),
    Quote(
        "路虽远，行则将至；事虽难，做则必成。",
        "2024-10-22",
        "做孜孜不倦的攀登者、奋斗者（金台潮声）",
        "https://paper.people.com.cn/rmrb/html/2024-10/22/nw.D110000renmrb_20241022_2-19.htm",
    ),
    Quote(
        "人生的很多事，不能急着要结果。",
        "2025-10-17",
        "人生的很多事，不能急着要结果（对话体坛名将）",
        "https://paper.people.com.cn/rmrb/pc/content/202510/17/content_30109917.html",
    ),
    Quote(
        "人惜秒秒时，海纳涓涓流。",
        "2026-04-11",
        "秒秒与涓涓（金台随感）",
        "https://paper.people.com.cn/rmrb/pc/content/202604/11/content_30150459.html",
    ),
    Quote(
        "有了理想，奋斗才有目标，人生才有航向。",
        "2023-07-04",
        "“有理想、敢担当、能吃苦、肯奋斗”（人民论坛）",
        "https://paper.people.com.cn/rmrbwap/html/2023-07/04/nw.D110000renmrb_20230704_3-04.htm",
    ),
    Quote(
        "让每一步都走得扎实而从容。",
        "2026-01-28",
        "找到自己的节奏",
        "https://paper.people.com.cn/rmrb/pc/content/202601/28/content_30136160.html",
    ),
    Quote(
        "逆境赋予生命更深沉的力量。",
        "2026-05-04",
        "以实干担当书写无悔青春（人民论坛）",
        "https://paper.people.com.cn/rmrb/pc/content/202605/04/content_30154797.html",
    ),
    Quote(
        "只有找到自己热爱的事业，才能坚持到最后。",
        "2025-10-30",
        "“热爱是扛过煎熬的良药”（对话体坛名将）",
        "https://paper.people.com.cn/rmrb/pc/content/202510/30/content_30112166.html",
    ),
    Quote(
        "脚踏实地方能行稳致远。",
        "2025-12-15",
        "干实事 出实绩（思想纵横）",
        "https://paper.people.com.cn/rmrb/pc/content/202512/15/content_30120418.html",
    ),
    Quote(
        "在春光中拔节生长，正是爱惜韶华的最好方式。",
        "2026-04-20",
        "迎着春光拔节生长（金台随笔）",
        "https://paper.people.com.cn/rmrb/pc/content/202604/20/content_30152053.html",
    ),
    Quote(
        "恰是一生好年华，正是发奋学习时。",
        "2021-12-09",
        "让勤奋学习成为青春远航的动力（新论）",
        "https://paper.people.com.cn/rmrbwap/html/2021-12/09/nw.D110000renmrb_20211209_2-05.htm",
    ),
    Quote(
        "抓住了当下，就是抓住了未来。",
        "2023-10-29",
        "千里之行始于足下（青春之声）",
        "https://paper.people.com.cn/rmrb/html/2023-10/29/nw.D110000renmrb_20231029_2-06.htm",
    ),
    Quote(
        "天下事难在坚持，成在坚持。",
        "2022-03-31",
        "在坚持中成就伟业（人民论坛）",
        "https://paper.people.com.cn/rmrbwap/html/2022-03/31/nw.D110000renmrb_20220331_3-04.htm",
    ),
    Quote(
        "既稳住心神，更放开手脚。",
        "2025-06-17",
        "欲成大器先沉住气（人民论坛）",
        "https://paper.people.com.cn/rmrb/pc/content/202506/17/content_30079791.html",
    ),
    Quote(
        "坚持梦想，总会充满能量。",
        "2025-12-26",
        "“坚持梦想，总会充满能量”（对话体坛名将）",
        "https://paper.people.com.cn/rmrb/pc/content/202512/26/content_30127223.html",
    ),
    Quote(
        "既要多读书，更要读好书。",
        "2026-02-13",
        "既要多读书，更要读好书（有所思）",
        "https://paper.people.com.cn/rmrb/pc/content/202602/13/content_30140680.html",
    ),
    Quote(
        "每条赛道都可能通往闪闪发光的人生。",
        "2025-07-20",
        "追风赶月莫停留（青年观）",
        "https://paper.people.com.cn/rmrb/pc/content/202507/20/content_30088902.html",
    ),
    Quote(
        "为者常成，行者常至。",
        "2025-10-21",
        "新时代“实”字说",
        "https://paper.people.com.cn/rmrb/pc/content/202510/21/content_30110477.html",
    ),
    Quote(
        "于险阻中见境界，于喘息中砺心志，于俯仰间悟人生。",
        "2026-02-24",
        "“上山”的真谛（金台随笔）",
        "https://paper.people.com.cn/rmrb/pc/content/202602/24/content_30141622.html",
    ),
    Quote(
        "在不经意间散发出的微光，一样能够照亮他人。",
        "2026-11-30",
        "有一种“得意”（金台随感）",
        "https://paper.people.com.cn/rmrb/pc/content/202611/30/content_30193775.html",
    ),
    Quote(
        "九层之台，起于累土；千里之行，始于足下。",
        "2026-11-02",
        "把阶段性工作与长期性目标结合起来（思想纵横）",
        "https://paper.people.com.cn/rmrb/pc/content/202611/02/content_30188797.html",
    ),
    Quote(
        "因为热爱，所以坚持。",
        "2023-09-29",
        "因为热爱，所以坚持（钱塘观澜）",
        "https://paper.people.com.cn/rmrbwap/html/2023-09/29/nw.D110000renmrb_20230929_4-05.htm",
    ),
    Quote(
        "岁月的长河日夜奔流，才能冲刷出平坦的河床。",
        "2025-01-17",
        "把流动的时间变成灵动的历史（人民论坛）",
        "https://paper.people.com.cn/rmrb/pc/content/202501/17/content_30052478.html",
    ),
    Quote(
        "每一步都脚踏实地，才能实现远大目标。",
        "2025-07-08",
        "“每一步都脚踏实地，才能实现远大目标”（竞技观察）",
        "https://paper.people.com.cn/rmrb/pc/content/202507/08/content_30085677.html",
    ),
    Quote(
        "人生因梦想而闪耀，青春因拼搏而精彩。",
        "2023-11-13",
        "青春因拼搏而精彩（今日谈）",
        "https://paper.people.com.cn/rmrb/html/2023-11/13/nw.D110000renmrb_20231113_7-01.htm",
    ),
    Quote(
        "志之所趋，无远弗届，穷山距海，不能限也。",
        "2024-07-21",
        "执青春之笔 书奋斗篇章（青春之声）",
        "https://paper.people.com.cn/rmrb/html/2024-07/21/nw.D110000renmrb_20240721_2-05.htm",
    ),
)


def quote_for(day, offset=0):
    # Advancing the offset on manual changes also advances tomorrow's selection.
    return QUOTES[((day - date(2026, 12, 16)).days + offset) % len(QUOTES)]
