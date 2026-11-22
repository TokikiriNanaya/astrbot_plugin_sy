import re
import datetime
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict, Any
from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent


class CommandUtils:
    """命令工具类，用于处理多命令指令"""
    
    @staticmethod
    def parse_multi_command(command: str) -> Tuple[str, List[str], Optional[dict]]:
        """
        解析命令字符串，处理包含 "--" 的完整指令和 "----" 的自定义标识
        
        Args:
            command: 原始命令字符串，如 "/rmd--ls" 或 "/rmd--ls----决定是放在开头还是末尾的指令--要说的话"
            
        Returns:
            Tuple[str, List[str], Optional[dict]]: (显示命令, 执行命令列表, 自定义标识信息)
            - 显示命令: 用于显示的命令字符串，保持原始格式
            - 执行命令列表: 处理后的命令列表，用于实际执行
            - 自定义标识信息: 包含自定义文字和位置的字典，如果没有则为None
        """
        # 首先检查是否包含 "----" 分隔符（自定义标识）
        custom_identifier = None
        if "----" in command:
            parts = command.split("----")
            if len(parts) >= 2:
                # 提取自定义标识信息
                command_part = parts[0].strip()
                custom_part = parts[1].strip()
                
                # 解析自定义标识
                custom_identifier = CommandUtils._parse_custom_identifier(custom_part)
                
                # 使用处理后的命令部分继续解析
                command = command_part
        
        # 检查是否包含 "--" 分隔符
        if "--" in command:
            # 使用 "--" 分割命令
            parts = command.split("--")
            # 过滤空字符串并去除首尾空格
            parts = [part.strip() for part in parts if part.strip()]
            
            if len(parts) == 0:
                return command, [], custom_identifier
            elif len(parts) == 1:
                # 只有一个部分，直接返回
                return command, [parts[0]], custom_identifier
            else:
                # 多个部分，需要组合成完整指令
                # 第一个部分应该是主命令（如 /rmd），其余部分是子命令
                main_cmd = parts[0]
                sub_cmds = parts[1:]
                
                # 组合成完整的指令
                full_command = main_cmd + " " + " ".join(sub_cmds)
                
                # 显示命令保持原始格式（如 /rmd--ls），执行命令是组合后的完整指令（如 /rmd ls）
                return command, [full_command], custom_identifier
        else:
            # 没有 "--" 分隔符，这是单个命令
            return command, [command], custom_identifier
    
    @staticmethod
    def _parse_custom_identifier(custom_part: str) -> Optional[dict]:
        """
        解析自定义标识部分
        
        Args:
            custom_part: 自定义标识字符串，如 "决定是放在开头还是末尾的指令--要说的话"
            
        Returns:
            Optional[dict]: 包含自定义文字和位置的字典，格式为：
            {
                "text": "要说的话",
                "position": "start" 或 "end"
            }
        """
        if not custom_part:
            return None
            
        # 检查是否包含 "--" 分隔符来分割位置和文字
        if "--" in custom_part:
            parts = custom_part.split("--")
            if len(parts) >= 2:
                position_part = parts[0].strip()
                text_part = parts[1].strip()
                
                # 判断位置
                position = "start"  # 默认放在开头
                if "末尾" in position_part or "后面" in position_part or "end" in position_part.lower() or "after" in position_part.lower():
                    position = "end"
                elif "开头" in position_part or "前面" in position_part or "start" in position_part.lower() or "before" in position_part.lower():
                    position = "start"
                
                return {
                    "text": text_part,
                    "position": position
                }
        
        # 如果没有 "--" 分隔符，整个字符串作为文字，默认放在开头
        return {
            "text": custom_part,
            "position": "start"
        }
    
    @staticmethod
    def validate_commands(commands: List[str], custom_prefix: str = "/") -> Tuple[bool, str]:
        """
        验证命令列表的有效性
        
        Args:
            commands: 命令列表
            custom_prefix: 自定义命令符号，默认为"/"，可以为空字符串表示无需符号
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not commands:
            return False, "没有有效的命令"
        
        for i, cmd in enumerate(commands):
            # 如果自定义前缀为空，则不检查前缀
            if custom_prefix and not cmd.startswith(custom_prefix):
                return False, f"命令 {i+1} 格式错误，必须以 {custom_prefix} 开头：{cmd}"
            
            # 检查命令长度
            if len(cmd) < 1:
                return False, f"命令 {i+1} 太短：{cmd}"
            
            # 如果有前缀，检查去掉前缀后的长度
            if custom_prefix and len(cmd) <= len(custom_prefix):
                return False, f"命令 {i+1} 太短：{cmd}"
        
        return True, ""
    
    @staticmethod
    def format_command_display(display_command: str, commands: List[str]) -> str:
        """
        格式化命令显示信息
        
        Args:
            display_command: 原始显示命令
            commands: 执行命令列表
            
        Returns:
            str: 格式化后的显示信息
        """
        # 直接返回原始显示命令，保持用户输入的格式
        return display_command
    
    @staticmethod
    def get_command_description(commands: List[str]) -> str:
        """
        获取命令描述信息
        
        Args:
            commands: 命令列表
            
        Returns:
            str: 命令描述
        """
        # 现在只处理单个指令，commands列表应该只有一个元素
        if len(commands) == 1:
            return f"执行指令：{commands[0]}"
        else:
            # 这种情况理论上不应该发生，但为了安全起见
            return f"执行指令：{' '.join(commands)}"


class ParameterValidator:
    """参数验证工具类，用于统一处理重复的参数验证逻辑"""
    
    # 常量定义
    WEEK_MAP = {
        'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 
        'fri': 4, 'sat': 5, 'sun': 6
    }
    
    REPEAT_TYPES = ["daily", "weekly", "monthly", "yearly", "none"]
    HOLIDAY_TYPES = ["workday", "holiday"]
    
    @staticmethod
    def validate_and_adjust_parameters(week: Optional[str] = None, repeat: Optional[str] = None, holiday_type: Optional[str] = None) -> Tuple[bool, str, Optional[str], Optional[str], Optional[str]]:
        """
        验证并调整参数，处理参数错位的情况
        
        Args:
            week: 星期参数
            repeat: 重复类型参数
            holiday_type: 节假日类型参数
            
        Returns:
            Tuple[bool, str, Optional[str], Optional[str], Optional[str]]: 
            (是否成功, 错误信息, 调整后的week, 调整后的repeat, 调整后的holiday_type)
        """
        # 改进的参数处理逻辑：尝试调整星期和重复类型参数
        if week and week.lower() not in ParameterValidator.WEEK_MAP:
            # 星期格式错误，尝试将其作为repeat处理
            if (week.lower() in ParameterValidator.REPEAT_TYPES
                    or week.lower() in ParameterValidator.HOLIDAY_TYPES
                    or RepeatParser.parse(week).period != "none"):
                # week参数实际上可能是repeat参数
                if repeat:
                    # 如果repeat也存在，则将week和repeat作为组合
                    holiday_type = repeat  # 将原来的repeat视为holiday_type
                    repeat = week  # 将原来的week视为repeat
                else:
                    repeat = week  # 将原来的week视为repeat
                week = None  # 清空week，使用默认值（今天）
                logger.info(f"已将识别为重复类型，默认使用今天作为开始日期")
            else:
                return False, "星期格式错误，可选值：mon,tue,wed,thu,fri,sat,sun", None, None, None

        # 特殊处理: 检查repeat是否包含节假日类型信息
        if repeat:
            parts = repeat.split()
            if len(parts) == 2 and parts[1] in ParameterValidator.HOLIDAY_TYPES:
                # 如果repeat参数包含两部分，且第二部分是workday或holiday
                repeat = parts[0]  # 提取重复类型
                holiday_type = parts[1]  # 提取节假日类型

        # 验证重复类型（支持扩展：monthly_nth_<n>_<weekday>、monthly_last）
        if repeat and repeat.lower() != "none" and RepeatParser.parse(repeat).period == "none":
            return False, "重复类型错误，可选值：daily,weekly,monthly,yearly,none，复杂类型如 monthly_nth_4_sat（每月第4个周六，n只能是1-5）、monthly_nth_4_sat_prev（其前一天，偏移N为1-7）、monthly_last（每月最后一天）", None, None, None
            
        # 验证节假日类型
        if holiday_type and holiday_type.lower() not in ParameterValidator.HOLIDAY_TYPES:
            return False, "节假日类型错误，可选值：workday(仅工作日执行)，holiday(仅法定节假日执行)", None, None, None

        return True, "", week, repeat, holiday_type


class DateTimeProcessor:
    """日期时间处理工具类"""
    
    @staticmethod
    def adjust_datetime_for_week(dt: datetime.datetime, week: Optional[str] = None) -> datetime.datetime:
        """
        根据指定星期调整日期时间
        
        Args:
            dt: 原始日期时间
            week: 星期参数
            
        Returns:
            datetime.datetime: 调整后的日期时间
        """
        if week:
            target_weekday = ParameterValidator.WEEK_MAP[week.lower()]
            current_weekday = dt.weekday()
            days_ahead = target_weekday - current_weekday
            if days_ahead <= 0:  # 如果目标星期已过，调整到下周
                days_ahead += 7
            dt += datetime.timedelta(days=days_ahead)
        return dt
    
    @staticmethod
    def build_final_repeat(repeat: Optional[str] = None, holiday_type: Optional[str] = None) -> str:
        """
        构建最终的重复类型字符串
        
        Args:
            repeat: 重复类型
            holiday_type: 节假日类型
            
        Returns:
            str: 最终的重复类型字符串
        """
        final_repeat = repeat.lower() if repeat else "none"
        if repeat and holiday_type:
            final_repeat = f"{repeat.lower()}_{holiday_type.lower()}"
        return final_repeat


@dataclass
class RepeatSpec:
    """结构化的重复规则描述

    Attributes:
        period: 周期类型 none / daily / weekly / monthly / yearly
        kind: 规则种类 normal / workday / holiday / nth / last_day
        nth: kind=nth 时，第几个（1-5）
        weekday: kind=nth 时，星期几（0-6，周一为0）
        offset: kind=nth 时，相对该星期几的天数偏移（-7~7，0 表示当天）。
                例如 -1 表示前一天、+1 表示后一天；触发日 = 第n个weekday + offset 天
    """
    period: str = "none"
    kind: str = "normal"
    nth: Optional[int] = None
    weekday: Optional[int] = None
    offset: int = 0


class RepeatParser:
    """repeat 字符串解析器：统一解析与描述，宽容别名，未知格式回退为一次性"""

    WEEK_ALIAS = {
        "mon": 0, "tue": 1, "wed": 2, "thu": 3,
        "fri": 4, "sat": 5, "sun": 6,
    }
    WEEK_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    # 偏移别名：前一天/后一天，以及前/后 N 天的中文写法
    OFFSET_ALIAS = {
        "prev": -1, "previous": -1, "before": -1, "前": -1, "前一天": -1,
        "next": 1, "following": 1, "after": 1, "后": 1, "后一天": 1,
    }

    @classmethod
    def _parse_offset(cls, offset_str: Optional[str]) -> Optional[int]:
        """解析偏移后缀，返回 -7~7 的整数；无效返回 None

        支持：prev/before/-1（前一天）、next/after/+1（后一天）、-2/+2（前/后两天）、
        中文 前/后/前一天/后一天/前2天/后2天
        """
        if not offset_str:
            return 0
        o = offset_str.strip().lower()
        if o in cls.OFFSET_ALIAS:
            return cls.OFFSET_ALIAS[o]
        # 数字偏移：-1 / +1 / -2 / 2 / 前2天 / 后3天
        m = re.fullmatch(r"([+-]?)(\d{1,2})(?:天|d)?", o)
        if m:
            num = int(m.group(2))
            if 1 <= num <= 7:
                return -num if m.group(1) == "-" else num
        m = re.fullmatch(r"(前|后)(\d{1,2})天?", o)
        if m:
            num = int(m.group(2))
            if 1 <= num <= 7:
                return -num if m.group(1) == "前" else num
        return None

    @classmethod
    def parse(cls, repeat: Optional[str]) -> RepeatSpec:
        """把 repeat 字符串解析为 RepeatSpec，未知格式回退为一次性

        支持的格式：
        - 基础：none / daily / weekly / monthly / yearly
        - 节假日：daily_workday / daily_holiday / weekly_workday 等
        - 复杂：monthly_nth_<n>_<weekday>（如 monthly_nth_4_sat）、monthly_last
        - 偏移：monthly_nth_<n>_<weekday>_<offset>，如 monthly_nth_4_sat_prev（前一天）、
                monthly_nth_4_sat_next（后一天）、monthly_nth_4_sat_-2（前两天）
        - 宽容别名：monthly_4th_sat / 4th_sat / last_day 等
        """
        if not repeat:
            return RepeatSpec()
        r = repeat.strip().lower()

        # 每月第 n 个周几（可带偏移）：monthly_nth_4_sat[_prev/_next/_-2]
        m = re.match(r"(?:monthly_)?(?:nth_)?(\d{1,2})(?:st|nd|rd|th)?_([a-z]+)(?:_([+\-\w\u4e00-\u9fa5]+))?", r)
        if m and m.group(2) in cls.WEEK_ALIAS:
            nth = int(m.group(1))
            if 1 <= nth <= 5:
                offset = cls._parse_offset(m.group(3))
                if offset is None:
                    logger.warning(f"重复类型 {repeat!r} 的偏移量无效，回退为一次性")
                    return RepeatSpec()
                return RepeatSpec("monthly", "nth", nth, cls.WEEK_ALIAS[m.group(2)], offset)
            # n 超出 1-5 时任何月份都不可能存在（如"第6个周六"），回退为一次性，
            # 由上层校验（ParameterValidator）明确报错，避免静默创建永不触发的任务
            logger.warning(f"重复类型 {repeat!r} 的第 {nth} 个周几超出合法范围 1-5")
            return RepeatSpec()

        # 每月最后一天：monthly_last / monthly_last_day / last / last_day
        if r in ("monthly_last", "monthly_last_day", "last", "last_day"):
            return RepeatSpec("monthly", "last_day")

        # 现有值：daily_workday / daily_holiday / weekly_workday 等
        period, sep, holiday = r.partition("_")
        if sep and holiday in ("workday", "holiday"):
            return RepeatSpec(period, holiday)

        # 普通类型：none/daily/weekly/monthly/yearly
        if r in ("none", "daily", "weekly", "monthly", "yearly"):
            return RepeatSpec(r, "normal")

        # 未知格式，回退为一次性
        return RepeatSpec()

    @classmethod
    def describe(cls, repeat: Optional[str]) -> str:
        """把 repeat 字符串转为人类可读描述（用于列表/回显）"""
        spec = cls.parse(repeat)
        base = {
            "none": "一次性", "daily": "每天", "weekly": "每周",
            "monthly": "每月", "yearly": "每年",
        }.get(spec.period, "一次性")

        if spec.kind == "workday":
            return {
                "daily": "每个工作日（法定节假日不触发）",
                "weekly": "每周的这一天，仅工作日触发",
                "monthly": "每月的这一天，仅工作日触发",
                "yearly": "每年的这一天，仅工作日触发",
            }.get(spec.period, "仅工作日触发")
        if spec.kind == "holiday":
            return {
                "daily": "每个法定节假日",
                "weekly": "每周的这一天，仅法定节假日触发",
                "monthly": "每月的这一天，仅法定节假日触发",
                "yearly": "每年的这一天，仅法定节假日触发",
            }.get(spec.period, "仅法定节假日触发")
        if spec.kind == "nth" and spec.nth is not None and spec.weekday is not None:
            desc = f"每月第{spec.nth}个{cls.WEEK_NAMES[spec.weekday]}"
            offset = getattr(spec, "offset", 0)
            if offset == -1:
                return desc + "前一天"
            if offset == 1:
                return desc + "后一天"
            if offset < 0:
                return desc + f"前{-offset}天"
            if offset > 0:
                return desc + f"后{offset}天"
            return desc
        if spec.kind == "last_day":
            return "每月最后一天"
        return base


class RepeatDescriptionGenerator:
    """重复类型描述生成器"""
    
    @staticmethod
    def generate_repeat_description(repeat: Optional[str] = None, holiday_type: Optional[str] = None) -> str:
        """
        根据重复类型和节假日类型生成文本说明
        
        Args:
            repeat: 重复类型
            holiday_type: 节假日类型
            
        Returns:
            str: 重复类型描述
        """
        # 复合字符串（如 monthly_nth_4_sat、monthly_last、daily_workday）直接走统一解析
        if repeat and "_" in repeat and not holiday_type:
            return RepeatParser.describe(repeat)

        if repeat == "daily" and not holiday_type:
            return "每天重复"
        elif repeat == "daily" and holiday_type == "workday":
            return "每个工作日重复（法定节假日不触发）"
        elif repeat == "daily" and holiday_type == "holiday":
            return "每个法定节假日重复"
        elif repeat == "weekly" and not holiday_type:
            return "每周重复"
        elif repeat == "weekly" and holiday_type == "workday":
            return "每周的这一天重复，但仅工作日触发"
        elif repeat == "weekly" and holiday_type == "holiday":
            return "每周的这一天重复，但仅法定节假日触发"
        elif repeat == "monthly" and not holiday_type:
            return "每月重复"
        elif repeat == "monthly" and holiday_type == "workday":
            return "每月的这一天重复，但仅工作日触发"
        elif repeat == "monthly" and holiday_type == "holiday":
            return "每月的这一天重复，但仅法定节假日触发"
        elif repeat == "yearly" and not holiday_type:
            return "每年重复"
        elif repeat == "yearly" and holiday_type == "workday":
            return "每年的这一天重复，但仅工作日触发"
        elif repeat == "yearly" and holiday_type == "holiday":
            return "每年的这一天重复，但仅法定节假日触发"
        else:
            return "一次性"


class ItemBuilder:
    """数据项构建器"""
    
    @staticmethod
    def build_reminder_item(text: str, dt: datetime.datetime, creator_id: str, creator_name: Optional[str],
                          final_repeat: str, target_user_id: Optional[str] = None,
                          at_all: bool = False) -> Dict[str, Any]:
        """构建提醒数据项"""
        actual_creator_id = target_user_id if target_user_id else creator_id
        item = {
            "text": text,
            "datetime": dt.strftime("%Y-%m-%d %H:%M"),
            "user_name": creator_name or creator_id,
            "repeat": final_repeat,
            "creator_id": actual_creator_id,
            "creator_name": creator_name,
            "is_task": False
        }
        if at_all:
            item["at_all"] = True
        return item
    
    @staticmethod
    def build_task_item(text: str, dt: datetime.datetime, creator_id: str, creator_name: Optional[str],
                       final_repeat: str, target_user_id: Optional[str] = None,
                       at_all: bool = False) -> Dict[str, Any]:
        """构建任务数据项"""
        actual_creator_id = target_user_id if target_user_id else creator_id
        item = {
            "text": text,
            "datetime": dt.strftime("%Y-%m-%d %H:%M"),
            "user_name": creator_name or creator_id,
            "repeat": final_repeat,
            "creator_id": actual_creator_id,
            "creator_name": creator_name,
            "is_task": True
        }
        if at_all:
            item["at_all"] = True
        return item
    
    @staticmethod
    def build_command_task_item(clean_display_command: str, commands: List[str], dt: datetime.datetime, 
                               creator_id: str, creator_name: Optional[str], final_repeat: str,
                               custom_identifier: Optional[dict] = None) -> Dict[str, Any]:
        """构建指令任务数据项"""
        return {
            "text": clean_display_command,
            "commands": commands,
            "datetime": dt.strftime("%Y-%m-%d %H:%M"),
            "user_name": creator_name or creator_id, 
            "repeat": final_repeat,
            "creator_id": creator_id,
            "creator_name": creator_name,
            "is_task": True,
            "is_command_task": True,
            "custom_identifier": custom_identifier
        }


class SessionHelper:
    """会话辅助工具类"""
    
    @staticmethod
    def get_session_info(event: AstrMessageEvent, unique_session: bool) -> Tuple[str, str, str]:
        """
        获取会话相关信息
        
        Args:
            event: 消息事件
            unique_session: 是否启用会话隔离
            
        Returns:
            Tuple[str, str, str]: (creator_id, raw_msg_origin, msg_origin)
        """
        creator_id = event.get_sender_id()
        raw_msg_origin = event.unified_msg_origin
        
        if unique_session:
            # 使用会话隔离 - 直接实现逻辑，避免依赖tools
            msg_origin = SessionHelper._get_session_id_with_isolation(raw_msg_origin, creator_id)
        else:
            msg_origin = raw_msg_origin
            
        return creator_id, raw_msg_origin, msg_origin
    
    @staticmethod
    def _get_session_id_with_isolation(msg_origin: str, creator_id: Optional[str] = None) -> str:
        """
        根据会话隔离设置，获取正确的会话ID
        
        Args:
            msg_origin: 原始会话ID
            creator_id: 创建者ID
            
        Returns:
            str: 处理后的会话ID
        """
        # 如果启用了会话隔离，并且有创建者ID，则在会话ID中添加用户标识
        if creator_id and ":" in msg_origin:
            # 在群聊环境中添加用户ID
            if (":GroupMessage:" in msg_origin or 
                "@chatroom" in msg_origin or
                ":ChannelMessage:" in msg_origin):
                # 分割会话ID并在末尾添加用户标识
                parts = msg_origin.rsplit(":", 1)
                if len(parts) == 2:
                    return f"{parts[0]}:{parts[1]}_{creator_id}"
        
        return msg_origin
    
    @staticmethod
    def get_creator_info(event: AstrMessageEvent) -> Tuple[str, Optional[str]]:
        """
        获取创建者信息
        
        Args:
            event: 消息事件
            
        Returns:
            Tuple[str, Optional[str]]: (creator_id, creator_name)
        """
        creator_id = event.get_sender_id()
        creator_name = None
        
        # 尝试多种方式获取用户昵称
        try:
            # 首先尝试使用 get_sender_name() 方法
            creator_name = event.get_sender_name()
            if not creator_name:
                # 如果为空，再尝试直接访问属性
                if hasattr(event.message_obj, 'sender') and hasattr(event.message_obj.sender, 'nickname'):
                    creator_name = event.message_obj.sender.nickname
        except Exception as e:
            logger.warning(f"获取用户昵称失败: {e}")
            
        return creator_id, creator_name
    
    @staticmethod
    async def find_user_id_by_name(bot, event: AstrMessageEvent, user_name: str) -> Optional[str]:
        """
        根据用户名查找用户ID（仅在群聊中有效）
        
        Args:
            bot: bot实例
            event: 消息事件
            user_name: 要查找的用户名
            
        Returns:
            Optional[str]: 找到的用户ID，如果未找到则返回None
        """
        # 只在群聊中进行查找
        if event.is_private_chat():
            return None
            
        try:
            group_id = int(event.get_group_id())
            # 获取群成员列表
            members = await bot.get_group_member_list(group_id=group_id)
            
            # 遍历成员列表，查找匹配的用户名
            for member in members:
                if member.get("user_id"):
                    # 检查昵称或群名片是否匹配
                    nickname = member.get("nickname", "")
                    card = member.get("card", "")
                    
                    # 优先匹配群名片，其次匹配昵称
                    if (card and card == user_name) or (nickname and nickname == user_name):
                        return str(member["user_id"])
                        
        except Exception as e:
            logger.warning(f"查找用户ID失败: {e}")
            
        return None
    
    @staticmethod
    def build_remote_session_id(event: AstrMessageEvent, group_id: str, unique_session: bool) -> str:
        """
        构建远程群聊的会话ID
        
        Args:
            event: 消息事件
            group_id: 群聊ID
            unique_session: 是否启用会话隔离
            
        Returns:
            str: 会话ID
        """
        creator_id = event.get_sender_id()
        
        # 获取平台ID（兼容v3/v4）
        try:
            # 优先使用事件对象的方法获取平台ID
            platform_id = event.get_platform_id() if hasattr(event, 'get_platform_id') else 'unknown'
            if platform_id == 'unknown':
                # 如果失败，尝试从origin解析
                from .utils import get_platform_id_from_origin
                platform_id = get_platform_id_from_origin(event.unified_msg_origin)
        except:
            platform_id = 'unknown'
        
        if unique_session:
            # 使用会话隔离
            return f"{platform_id}:GroupMessage:{group_id}_{creator_id}"
        else:
            return f"{platform_id}:GroupMessage:{group_id}"


class ResultFormatter:
    """结果格式化工具类"""
    
    @staticmethod
    def format_success_message(item_type: str, text: str, dt: datetime.datetime,
                             start_str: str, repeat_str: str, group_id: Optional[str] = None) -> str:
        """
        格式化成功消息
        
        Args:
            item_type: 项目类型（提醒/任务/指令任务）
            text: 内容
            dt: 日期时间
            start_str: 开始时间描述
            repeat_str: 重复类型描述
            group_id: 群聊ID（可选）
            
        Returns:
            str: 格式化后的消息
        """
        location_str = f"在群聊 {group_id} " if group_id else ""
        
        if item_type == "指令任务":
            command_desc = CommandUtils.get_command_description([text]) if isinstance(text, str) else text
            return f"已{location_str}设置指令任务:\n{command_desc}\n时间: {dt.strftime('%Y-%m-%d %H:%M')}\n{start_str}{repeat_str}\n\n使用 /rmd ls 查看所有提醒和任务"
        else:
            return f"已{location_str}设置{item_type}:\n内容: {text}\n时间: {dt.strftime('%Y-%m-%d %H:%M')}\n{start_str}{repeat_str}\n\n使用 /rmd ls 查看所有提醒和任务"
    
    @staticmethod
    def get_week_start_description(dt: datetime.datetime, week: Optional[str] = None) -> str:
        """
        获取星期开始描述
        
        Args:
            dt: 日期时间
            week: 星期参数
            
        Returns:
            str: 星期开始描述
        """
        if not week:
            return ""
        
        week_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        return f"从{week_names[dt.weekday()]}开始，"


class UnifiedCommandProcessor:
    """统一命令处理器，整合所有添加操作的通用逻辑"""
    
    def __init__(self, star_instance):
        """
        初始化处理器
        
        Args:
            star_instance: 主插件实例
        """
        self.star = star_instance
        self.context = star_instance.context
        self.reminder_data = star_instance.reminder_data
        self.data_file = star_instance.data_file
        self.scheduler_manager = star_instance.scheduler_manager
        self.unique_session = star_instance.unique_session
        # 移除对tools的直接引用，避免循环依赖
        self.custom_command_prefix = star_instance.custom_command_prefix
    
    async def process_add_item(self, event: AstrMessageEvent, item_type: str, content: str,
                              time_str: str, week: Optional[str] = None, repeat: Optional[str] = None,
                              holiday_type: Optional[str] = None, group_id: Optional[str] = None,
                              time_already_parsed: bool = False, user_name: Optional[str] = None,
                              at_all: bool = False):
        """
        统一处理添加项目的逻辑
        
        Args:
            event: 消息事件
            item_type: 项目类型 ('reminder', 'task', 'command_task')
            content: 内容（提醒文本、任务文本或命令）
            time_str: 时间字符串
            week: 星期参数
            repeat: 重复类型
            holiday_type: 节假日类型
            group_id: 群聊ID（远程操作时使用）
            time_already_parsed: 时间是否已经解析过（LLM工具使用）
            
        Yields:
            消息结果
        """
        try:
            # 1. 解析时间
            if time_already_parsed:
                # 时间已经解析过，直接使用
                datetime_str = time_str
            else:
                # 需要解析时间（手动命令使用）
                from .utils import parse_datetime
                try:
                    datetime_str = parse_datetime(time_str)
                except ValueError as e:
                    yield event.plain_result(str(e))
                    return

            # 2. 验证并调整参数
            success, error_msg, week, repeat, holiday_type = ParameterValidator.validate_and_adjust_parameters(
                week, repeat, holiday_type
            )
            if not success:
                yield event.plain_result(error_msg)
                return

            # 3. 处理特殊的指令任务逻辑
            commands: Optional[List[str]] = None
            custom_identifier = None
            clean_display_command = content
            
            if item_type == 'command_task':
                # 解析多命令指令
                display_command, commands, custom_identifier = CommandUtils.parse_multi_command(content)
                
                # 验证命令列表
                if commands:
                    is_valid, error_msg = CommandUtils.validate_commands(commands, self.custom_command_prefix)
                    if not is_valid:
                        yield event.plain_result(f"指令格式错误：{error_msg}")
                        return
                else:
                    yield event.plain_result("指令格式错误：未能解析出有效指令。")
                    return

                # 格式化显示命令
                clean_display_command = CommandUtils.format_command_display(display_command, commands)

            # 4. 获取会话信息
            creator_id, creator_name = SessionHelper.get_creator_info(event)
            
            if group_id:
                # 远程群聊操作
                msg_origin = SessionHelper.build_remote_session_id(event, group_id, self.unique_session)
            else:
                # 本地操作
                _creator_id, raw_msg_origin, msg_origin = SessionHelper.get_session_info(
                    event, self.unique_session
                )
                # 确保 creator_id 和 creator_name 是从 get_creator_info 获取的
                creator_id = _creator_id

            # 4.1. 在群聊中根据user_name查找目标用户ID（仅对提醒和任务生效）
            target_user_id = None
            if item_type in ['reminder', 'task'] and user_name and event.get_group_id():
                try:
                    bot = getattr(event, 'bot', None)
                    if not bot:
                        platform_id = event.unified_msg_origin.split(":")[0] if ":" in event.unified_msg_origin else None
                        if platform_id:
                            platform_inst = self.context.get_platform_inst(platform_id)
                            if platform_inst and hasattr(platform_inst, 'bot'):
                                bot = platform_inst.bot
                    if bot:
                        target_user_id = await SessionHelper.find_user_id_by_name(bot, event, user_name)
                        if target_user_id:
                            creator_name = user_name
                            logger.info(f"找到目标用户: {user_name} -> {target_user_id}")
                    else:
                        logger.warning("无法获取bot实例，跳过目标用户查找")
                except Exception as e:
                    logger.warning(f"查找目标用户失败: {e}")

            # 5. 确保key存在
            actual_key = self.star.compatibility_handler.ensure_key_exists(msg_origin)

            # 5.1. 检查提醒数量限制
            from .utils import check_reminder_limit
            can_create, error_msg = check_reminder_limit(
                self.reminder_data, 
                actual_key, 
                self.star.max_reminders_per_user, 
                self.unique_session, 
                creator_id
            )
            if not can_create:
                yield event.plain_result(error_msg)
                return

            # 6. 处理日期时间
            dt = datetime.datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")
            dt = DateTimeProcessor.adjust_datetime_for_week(dt, week)

            # 7. 构建最终重复类型
            final_repeat = DateTimeProcessor.build_final_repeat(repeat, holiday_type)

            # 8. 构建数据项
            if item_type == 'command_task':
                if commands:
                    item = ItemBuilder.build_command_task_item(
                        clean_display_command, commands, dt, creator_id, creator_name,
                        final_repeat, custom_identifier
                    )
                else:
                    # This case should ideally not be reached if validation is correct
                    yield event.plain_result("创建指令任务失败：无效的指令。")
                    return
            elif item_type == 'task':
                item = ItemBuilder.build_task_item(
                    content, dt, creator_id, creator_name, final_repeat, target_user_id, at_all=at_all
                )
            else:  # reminder
                item = ItemBuilder.build_reminder_item(
                    content, dt, creator_id, creator_name, final_repeat, target_user_id, at_all=at_all
                )

            # 9. 保存数据
            self.reminder_data[actual_key].append(item)

            # 10. 设置定时任务并保存任务ID
            job_id = self.scheduler_manager.add_job(actual_key, item, dt)
            item["job_id"] = job_id  # 保存任务ID到数据中

            # 11. 保存数据文件
            from .utils import save_reminder_data
            await save_reminder_data(self.data_file, self.reminder_data)

            # 12. 生成并返回成功消息
            start_str = ResultFormatter.get_week_start_description(dt, week)
            repeat_str = RepeatDescriptionGenerator.generate_repeat_description(repeat, holiday_type)
            
            # 确定项目类型名称
            type_names = {
                'reminder': '提醒',
                'task': '任务',
                'command_task': '指令任务'
            }
            type_name = type_names.get(item_type, '项目')
            
            # 格式化成功消息
            if item_type == 'command_task':
                if commands:
                    command_desc = CommandUtils.get_command_description(commands)
                else:
                    command_desc = ""
                success_msg = ResultFormatter.format_success_message(
                    type_name, command_desc, dt, start_str, repeat_str, group_id
                )
            else:
                success_msg = ResultFormatter.format_success_message(
                    type_name, content, dt, start_str, repeat_str, group_id
                )
            
            yield event.plain_result(success_msg)

        except Exception as e:
            item_type_name = {'reminder': '提醒', 'task': '任务', 'command_task': '指令任务'}.get(item_type, '项目')
            yield event.plain_result(f"设置{item_type_name}时出错：{str(e)}")

class ListGenerator:
    """列表生成器"""

    @staticmethod
    def generate_list_string(reminders: List[Dict[str, Any]], next_times: Optional[Dict[int, Optional[str]]] = None) -> str:
        """
        生成带连续序号的提醒和任务列表字符串，包含重复情况

        不再显示时间锚点（内部基准，对用户无意义），只显示重复描述与实际下次触发时间。

        Args:
            reminders: 提醒和任务列表
            next_times: 可选，{序号(1-based): 下次触发时间字符串或None}，
                        用于展示每个条目实际的下次触发时间

        Returns:
            str: 格式化后的列表字符串
        """
        if not reminders:
            return "当前没有设置任何提醒或任务。"

        all_items_str = []
        reminders_list = [r for r in reminders if not r.get("is_task", False)]
        tasks_list = [r for r in reminders if r.get("is_task", False) and not r.get("is_command_task", False)]
        command_tasks_list = [r for r in reminders if r.get("is_command_task", False)]

        current_index = 1
        if reminders_list:
            all_items_str.append("\n提醒列表：")
            for r in reminders_list:
                repeat_info = ListGenerator._get_repeat_description(r.get("repeat", "none"))
                expire_info = ListGenerator._get_expire_description(r.get("expire_datetime"))
                next_info = ListGenerator._get_next_info(next_times, current_index)
                all_items_str.append(f"{current_index}. {r['text']} [{repeat_info}]{expire_info}{next_info}")
                current_index += 1

        if tasks_list:
            all_items_str.append("\n任务列表：")
            for r in tasks_list:
                repeat_info = ListGenerator._get_repeat_description(r.get("repeat", "none"))
                expire_info = ListGenerator._get_expire_description(r.get("expire_datetime"))
                next_info = ListGenerator._get_next_info(next_times, current_index)
                all_items_str.append(f"{current_index}. {r['text']} [{repeat_info}]{expire_info}{next_info}")
                current_index += 1

        if command_tasks_list:
            all_items_str.append("\n指令任务列表：")
            for r in command_tasks_list:
                command_text = r['text']
                repeat_info = ListGenerator._get_repeat_description(r.get("repeat", "none"))
                expire_info = ListGenerator._get_expire_description(r.get("expire_datetime"))
                next_info = ListGenerator._get_next_info(next_times, current_index)
                all_items_str.append(f"{current_index}. {command_text} [{repeat_info}]{expire_info}{next_info}")
                current_index += 1
        
        return "\n".join(all_items_str)

    @staticmethod
    def _get_next_info(next_times: Optional[Dict[int, Optional[str]]], index: int) -> str:
        """生成下次触发时间的显示片段"""
        if next_times is None or index not in next_times:
            return ""
        nxt = next_times[index]
        return f" (下次: {nxt})" if nxt else " (下次: 待定)"
    
    @staticmethod
    def _get_repeat_description(repeat_str: str) -> str:
        """
        获取重复类型的描述
        """
        if not repeat_str:
            return "一次性"
        return RepeatParser.describe(repeat_str)
    
    @staticmethod
    def _get_expire_description(expire_datetime: Optional[str]) -> str:
        """
        获取过期时间的描述
        
        Args:
            expire_datetime: 过期时间字符串
            
        Returns:
            str: 过期时间描述
        """
        if not expire_datetime:
            return ""
        
        return f" ⏰过期: {expire_datetime}"


async def collect_next_run_times(scheduler_manager, reminders: List[Dict[str, Any]]) -> Dict[int, Optional[str]]:
    """收集每个条目的下次【实际】触发时间（1-based 序号 → 时间字符串或 None）

    复用 scheduler 的真实触发时间计算（复杂类型精确计算，普通类型取 job.next_run_time），
    供 /rmd ls、/rmdg ls 与 LLM list 工具共用，保证各入口显示一致。
    """
    next_times: Dict[int, Optional[str]] = {}
    for idx, r in enumerate(reminders, start=1):
        nxt = None
        try:
            dt = await scheduler_manager.compute_next_run_time(r)
            if dt:
                nxt = dt.strftime("%Y-%m-%d %H:%M")
        except Exception:
            pass
        next_times[idx] = nxt
    return next_times