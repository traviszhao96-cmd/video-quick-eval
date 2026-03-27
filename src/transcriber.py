"""
音频转写模块
支持 Whisper 模型进行音频转文字
"""
import os
from abc import ABC, abstractmethod
from pathlib import Path

from faster_whisper import WhisperModel
from modelscope import snapshot_download

try:
    from .domain_terms import build_hotwords, build_initial_prompt, normalize_metaphysics_text
    from .models import TranscriptSegment, TranscriptResult
    from .utils import get_logger, get_model_dir, is_cuda_available, is_torch_installed
except ImportError:
    from domain_terms import build_hotwords, build_initial_prompt, normalize_metaphysics_text
    from models import TranscriptSegment, TranscriptResult
    from utils import get_logger, get_model_dir, is_cuda_available, is_torch_installed

logger = get_logger(__name__)

# Whisper 模型映射（使用 ModelScope 镜像）
MODEL_MAP = {
    "tiny": "pengzhendong/faster-whisper-tiny",
    'base': 'pengzhendong/faster-whisper-base',
    'small': 'pengzhendong/faster-whisper-small',
    'medium': 'pengzhendong/faster-whisper-medium',
    'large-v1': 'pengzhendong/faster-whisper-large-v1',
    'large-v2': 'pengzhendong/faster-whisper-large-v2',
    'large-v3': 'pengzhendong/faster-whisper-large-v3',
    'large-v3-turbo': 'pengzhendong/faster-whisper-large-v3-turbo',
}


class Transcriber(ABC):
    """转写器基类"""

    @abstractmethod
    def transcript(self, file_path: str) -> TranscriptResult:
        """
        转写音频文件

        :param file_path: 音频路径
        :return: TranscriptResult 对象
        """
        pass


class WhisperTranscriber(Transcriber):
    """Whisper 转写器"""

    def __init__(
            self,
            model_size: str = "base",
            device: str = 'cpu',
            compute_type: str = None,
            cpu_threads: int = 1,
            transcribe_options: dict = None,
    ):
        """
        初始化 Whisper 转写器

        :param model_size: 模型大小 (tiny/base/small/medium/large-v3等)
        :param device: 设备 (cpu/cuda)
        :param compute_type: 计算类型 (float16/int8等)
        :param cpu_threads: CPU 线程数
        """
        # 设备检测
        if device == 'cpu' or device is None:
            self.device = 'cpu'
        else:
            self.device = "cuda" if self._is_cuda() else "cpu"
            if device == 'cuda' and self.device == 'cpu':
                logger.warning('没有 CUDA，使用 CPU 进行计算')

        self.compute_type = compute_type or ("float16" if self.device == "cuda" else "int8")
        self.transcribe_options = transcribe_options or {}

        # 模型路径
        model_dir = get_model_dir("whisper")
        model_path = os.path.join(model_dir, f"whisper-{model_size}")

        # 下载模型（如果不存在）
        if not Path(model_path).exists():
            logger.info(f"模型 whisper-{model_size} 不存在，开始下载...")
            repo_id = MODEL_MAP.get(model_size)
            if not repo_id:
                raise ValueError(f"不支持的模型大小: {model_size}")

            model_path = snapshot_download(
                repo_id,
                local_dir=model_path,
            )
            logger.info("模型下载完成")

        # 加载模型
        logger.info(f"加载 Whisper 模型: {model_size}, 设备: {self.device}")
        self.model = WhisperModel(
            model_size_or_path=model_path,
            device=self.device,
            compute_type=self.compute_type,
            cpu_threads=cpu_threads,
            download_root=model_dir
        )
        logger.info("Whisper 模型加载完成")

    @staticmethod
    def _is_cuda() -> bool:
        """检查 CUDA 是否可用"""
        try:
            if is_cuda_available():
                logger.info("CUDA 可用，使用 GPU")
                return True
            elif is_torch_installed():
                logger.info("只装了 torch，但没有 CUDA，用 CPU")
                return False
            else:
                logger.warning("还没有安装 torch，请先安装")
                return False
        except ImportError:
            return False

    def transcript(self, file_path: str) -> TranscriptResult:
        """
        转写音频文件

        :param file_path: 音频文件路径
        :return: TranscriptResult 对象
        """
        try:
            logger.info(f"开始转写音频: {file_path}")
            language = str(self.transcribe_options.get("language", "zh")).strip().lower()
            language = None if language == "auto" else language
            hotwords = build_hotwords(self.transcribe_options.get("hotwords", []))
            initial_prompt = None if hotwords else (
                self.transcribe_options.get("initial_prompt")
                or build_initial_prompt(self.transcribe_options.get("hotwords", []))
            )
            condition_on_previous_text = self.transcribe_options.get(
                "condition_on_previous_text",
                False if hotwords else True,
            )
            options = {
                "language": language,
                "beam_size": self.transcribe_options.get("beam_size", 8),
                "best_of": self.transcribe_options.get("best_of", 5),
                "patience": self.transcribe_options.get("patience", 1.2),
                "repetition_penalty": self.transcribe_options.get("repetition_penalty", 1.05),
                "no_repeat_ngram_size": self.transcribe_options.get("no_repeat_ngram_size", 3),
                "temperature": self.transcribe_options.get("temperature", [0.0, 0.2, 0.4]),
                "compression_ratio_threshold": self.transcribe_options.get("compression_ratio_threshold", 2.2),
                "no_speech_threshold": self.transcribe_options.get("no_speech_threshold", 0.45),
                "condition_on_previous_text": condition_on_previous_text,
                "vad_filter": self.transcribe_options.get("vad_filter", True),
                "vad_parameters": self.transcribe_options.get(
                    "vad_parameters",
                    {"min_silence_duration_ms": 500, "speech_pad_ms": 200}
                ),
                "hallucination_silence_threshold": self.transcribe_options.get("hallucination_silence_threshold", 2),
                "chunk_length": self.transcribe_options.get("chunk_length", 30),
                "initial_prompt": initial_prompt,
                "hotwords": hotwords,
            }
            segments_raw, info = self.model.transcribe(file_path, **options)

            segments = []
            full_text = ""

            for seg in segments_raw:
                text = normalize_metaphysics_text(seg.text.strip())
                full_text += text + " "
                segments.append(TranscriptSegment(
                    start=seg.start,
                    end=seg.end,
                    text=text
                ))

            result = TranscriptResult(
                language=info.language,
                full_text=full_text.strip(),
                segments=segments,
                raw=None  # 原始 info 对象不可序列化，这里设为 None
            )

            logger.info(f"转写完成，语言: {info.language}, 片段数: {len(segments)}")
            return result

        except Exception as e:
            logger.error(f"转写失败：{e}")
            raise


def get_transcriber(
        transcriber_type: str = "whisper",
        model_size: str = "base",
        device: str = "cpu",
        transcribe_options: dict = None,
) -> Transcriber:
    """
    获取转写器实例

    :param transcriber_type: 转写器类型 (目前只支持 whisper)
    :param model_size: 模型大小
    :param device: 设备
    :return: 转写器实例
    """
    if transcriber_type.lower() == "whisper":
        return WhisperTranscriber(model_size=model_size, device=device, transcribe_options=transcribe_options)
    else:
        raise ValueError(f"不支持的转写器类型: {transcriber_type}")
