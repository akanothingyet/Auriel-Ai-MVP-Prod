"""
Text Extraction Data Models and Configurations - Checkpoint 9.6
Comprehensive data models for PaddleOCR-based text extraction system
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any, Union
from enum import Enum
import numpy as np


class SupportedLanguage(Enum):
    """Supported languages for text extraction (80+ languages from PaddleOCR)"""
    # Major world languages
    ENGLISH = "en"
    CHINESE_SIMPLIFIED = "ch"
    CHINESE_TRADITIONAL = "chinese_cht" 
    JAPANESE = "japan"
    KOREAN = "korean"
    RUSSIAN = "ru"
    SPANISH = "es"
    FRENCH = "fr"
    GERMAN = "german"
    ITALIAN = "it"
    PORTUGUESE = "pt"
    ARABIC = "ar"
    HINDI = "hi"
    
    # European languages
    DUTCH = "nl"
    SWEDISH = "sv"
    NORWEGIAN = "no"
    DANISH = "da"
    FINNISH = "fi"
    POLISH = "pl"
    CZECH = "czech"
    SLOVAK = "sk"
    HUNGARIAN = "hu"
    ROMANIAN = "ro"
    BULGARIAN = "bg"
    CROATIAN = "hr"
    SERBIAN = "sr"
    SLOVENIAN = "sl"
    LITHUANIAN = "lt"
    LATVIAN = "lv"
    ESTONIAN = "et"
    GREEK = "el"
    TURKISH = "tr"
    
    # Asian languages
    THAI = "th"
    VIETNAMESE = "vi"
    INDONESIAN = "id"
    MALAY = "ms"
    TAGALOG = "tl"
    BENGALI = "bn"
    TAMIL = "ta"
    TELUGU = "te"
    GUJARATI = "gu"
    KANNADA = "kn"
    MALAYALAM = "ml"
    MARATHI = "mr"
    PUNJABI = "pa"
    URDU = "ur"
    PERSIAN = "fa"
    HEBREW = "he"
    BURMESE = "my"
    MONGOLIAN = "mn"
    TIBETAN = "bo"
    
    # African languages
    AFRIKAANS = "af"
    SWAHILI = "sw"
    YORUBA = "yo"
    IGBO = "ig"
    HAUSA = "ha"
    AMHARIC = "am"
    
    # American languages  
    PORTUGUESE_BRAZIL = "pt_br"
    SPANISH_LATIN = "es_la"
    
    # Additional supported
    CATALAN = "ca"
    BASQUE = "eu"
    GALICIAN = "gl"
    WELSH = "cy"
    IRISH = "ga"
    SCOTTISH_GAELIC = "gd"
    MALTESE = "mt"
    LUXEMBOURGISH = "lb"
    ICELANDIC = "is"
    FAROESE = "fo"
    ALBANIAN = "sq"
    MACEDONIAN = "mk"
    BOSNIAN = "bs"
    MONTENEGRIN = "cnr"
    BELARUSIAN = "be"
    UKRAINIAN = "uk"
    KAZAKH = "kk"
    UZBEK = "uz"
    KYRGYZ = "ky"
    TAJIK = "tg"
    TURKMEN = "tk"
    AZERBAIJANI = "az"
    ARMENIAN = "hy"
    GEORGIAN = "ka"


class TextOrientation(Enum):
    """Text orientation detection"""
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical" 
    ROTATED_90 = "rotated_90"
    ROTATED_180 = "rotated_180"
    ROTATED_270 = "rotated_270"
    MIXED = "mixed"


class TextType(Enum):
    """Types of detected text"""
    PRINTED_TEXT = "printed"
    HANDWRITTEN = "handwritten"
    SCENE_TEXT = "scene"
    LOGO_TEXT = "logo"
    WATERMARK = "watermark"
    CAPTION = "caption"
    SUBTITLE = "subtitle"
    TABLE_TEXT = "table"
    FORM_TEXT = "form"
    MIXED = "mixed"


class TableCellType(Enum):
    """Table cell classification"""
    HEADER = "header"
    DATA = "data"  
    MERGED = "merged"
    EMPTY = "empty"


@dataclass
class TextBoundingBox:
    """Bounding box coordinates for detected text"""
    x1: float
    y1: float
    x2: float  
    y2: float
    confidence: float = 0.0
    
    @property
    def width(self) -> float:
        return self.x2 - self.x1
        
    @property
    def height(self) -> float:
        return self.y2 - self.y1
        
    @property
    def center_x(self) -> float:
        return (self.x1 + self.x2) / 2
        
    @property
    def center_y(self) -> float:
        return (self.y1 + self.y2) / 2
        
    @property
    def area(self) -> float:
        return self.width * self.height


@dataclass
class TextWord:
    """Individual word detection result"""
    text: str
    bbox: TextBoundingBox
    confidence: float
    language: SupportedLanguage = SupportedLanguage.ENGLISH
    text_type: TextType = TextType.PRINTED_TEXT
    orientation: TextOrientation = TextOrientation.HORIZONTAL
    font_size: Optional[float] = None
    is_bold: bool = False
    is_italic: bool = False
    color: Optional[Tuple[int, int, int]] = None
    background_color: Optional[Tuple[int, int, int]] = None


@dataclass
class TextLine:
    """Text line consisting of multiple words"""
    words: List[TextWord]
    text: str  # Combined text from all words
    bbox: TextBoundingBox  # Bounding box encompassing all words
    confidence: float  # Average confidence of all words
    language: SupportedLanguage = SupportedLanguage.ENGLISH
    text_type: TextType = TextType.PRINTED_TEXT
    orientation: TextOrientation = TextOrientation.HORIZONTAL
    line_height: Optional[float] = None
    baseline_y: Optional[float] = None
    
    @property
    def word_count(self) -> int:
        return len(self.words)
        
    @property
    def character_count(self) -> int:
        return len(self.text)


@dataclass
class DetectedText:
    """Complete text detection result for a region"""
    lines: List[TextLine]
    text: str  # Combined text from all lines
    bbox: TextBoundingBox  # Overall bounding box
    confidence: float  # Average confidence
    language: SupportedLanguage = SupportedLanguage.ENGLISH
    text_type: TextType = TextType.PRINTED_TEXT
    orientation: TextOrientation = TextOrientation.HORIZONTAL
    paragraph_id: Optional[str] = None
    reading_order: int = 0
    
    @property
    def line_count(self) -> int:
        return len(self.lines)
        
    @property
    def word_count(self) -> int:
        return sum(line.word_count for line in self.lines)
        
    @property
    def character_count(self) -> int:
        return len(self.text)


@dataclass
class TableCell:
    """Table cell structure"""
    text: str
    bbox: TextBoundingBox
    confidence: float
    row: int
    column: int
    row_span: int = 1
    col_span: int = 1
    cell_type: TableCellType = TableCellType.DATA
    text_alignment: str = "left"  # left, center, right, justify
    

@dataclass
class TableStructure:
    """Complete table structure recognition"""
    cells: List[List[TableCell]]  # 2D array of cells [row][col]
    bbox: TextBoundingBox
    confidence: float
    rows: int
    columns: int
    has_header: bool = False
    table_type: str = "standard"  # standard, form, invoice, etc.
    
    def get_cell(self, row: int, col: int) -> Optional[TableCell]:
        """Get cell at specific position"""
        if 0 <= row < len(self.cells) and 0 <= col < len(self.cells[row]):
            return self.cells[row][col]
        return None
        
    def to_csv(self) -> str:
        """Convert table to CSV format"""
        csv_lines = []
        for row in self.cells:
            csv_line = ",".join([f'"{cell.text}"' for cell in row])
            csv_lines.append(csv_line)
        return "\n".join(csv_lines)
        
    def to_html(self) -> str:
        """Convert table to HTML format"""
        html = ["<table>"]
        for i, row in enumerate(self.cells):
            if i == 0 and self.has_header:
                html.append("  <thead>")
                html.append("    <tr>")
                for cell in row:
                    html.append(f'      <th>{cell.text}</th>')
                html.append("    </tr>")
                html.append("  </thead>")
                html.append("  <tbody>")
            else:
                if i == 1 and self.has_header:
                    continue  # Skip, already processed as header
                html.append("    <tr>")
                for cell in row:
                    html.append(f'      <td>{cell.text}</td>')
                html.append("    </tr>")
        if self.has_header:
            html.append("  </tbody>")
        html.append("</table>")
        return "\n".join(html)


@dataclass
class HandwritingResult:
    """Handwriting recognition specific result"""
    text: str
    bbox: TextBoundingBox
    confidence: float
    writing_style: str = "cursive"  # cursive, print, mixed
    legibility_score: float = 0.0
    character_spacing: float = 0.0
    line_spacing: float = 0.0
    slant_angle: float = 0.0  # Degrees
    pressure_variation: float = 0.0


@dataclass
class LanguageDetectionResult:
    """Language detection result"""
    language: SupportedLanguage
    confidence: float
    alternative_languages: List[Tuple[SupportedLanguage, float]] = field(default_factory=list)
    script_type: str = "latin"  # latin, cyrillic, arabic, cjk, etc.


@dataclass
class TextExtractionRequest:
    """Request for text extraction analysis"""
    # Input data
    image_path: Optional[str] = None
    image_data: Optional[np.ndarray] = None
    video_path: Optional[str] = None
    frame_number: Optional[int] = None
    
    # Processing options
    target_languages: List[SupportedLanguage] = field(default_factory=lambda: [SupportedLanguage.ENGLISH])
    auto_detect_language: bool = True
    extract_tables: bool = True
    extract_handwriting: bool = True
    detect_orientation: bool = True
    
    # Quality filters
    min_confidence: float = 0.5
    min_text_size: int = 10
    max_detections: int = 1000
    
    # Output options
    preserve_layout: bool = True
    include_bbox: bool = True
    include_confidence: bool = True
    export_format: str = "json"  # json, xml, txt, csv
    
    # Performance options
    use_gpu: bool = True
    batch_size: int = 8
    max_image_size: int = 2048
    
    request_id: str = ""
    timestamp: Optional[float] = None


@dataclass
class TextExtractionResult:
    """Complete text extraction result"""
    request_id: str
    detected_texts: List[DetectedText]
    tables: List[TableStructure] = field(default_factory=list)
    handwriting: List[HandwritingResult] = field(default_factory=list)
    language_detection: Optional[LanguageDetectionResult] = None
    
    # Processing metadata
    total_text_regions: int = 0
    processing_time: float = 0.0
    model_version: str = ""
    confidence_threshold: float = 0.0
    languages_detected: List[SupportedLanguage] = field(default_factory=list)
    
    # Image metadata
    image_width: int = 0
    image_height: int = 0
    original_path: Optional[str] = None
    frame_number: Optional[int] = None
    timestamp: Optional[float] = None
    
    # Performance metrics
    detection_fps: float = 0.0
    recognition_fps: float = 0.0
    total_characters: int = 0
    total_words: int = 0
    total_lines: int = 0
    
    # Quality metrics
    average_confidence: float = 0.0
    high_confidence_ratio: float = 0.0  # Percentage above 0.8 confidence
    readability_score: float = 0.0
    
    @property
    def full_text(self) -> str:
        """Get all detected text combined"""
        return "\n".join([text.text for text in self.detected_texts])
        
    @property
    def text_by_confidence(self) -> List[DetectedText]:
        """Get texts sorted by confidence (highest first)"""
        return sorted(self.detected_texts, key=lambda x: x.confidence, reverse=True)
        
    @property
    def text_by_reading_order(self) -> List[DetectedText]:
        """Get texts sorted by reading order"""
        return sorted(self.detected_texts, key=lambda x: x.reading_order)


@dataclass
class BatchTextExtractionResult:
    """Results for batch text extraction processing"""
    results: List[TextExtractionResult]
    total_processing_time: float
    average_fps: float
    successful_extractions: int
    failed_extractions: int
    batch_id: str = ""
    
    @property
    def success_rate(self) -> float:
        total = self.successful_extractions + self.failed_extractions
        return self.successful_extractions / total if total > 0 else 0.0
        
    @property
    def total_characters_extracted(self) -> int:
        return sum(result.total_characters for result in self.results)
        
    @property
    def total_texts_detected(self) -> int:
        return sum(result.total_text_regions for result in self.results)


# PaddleOCR Model configurations
PADDLEOCR_MODELS = {
    "multilingual": {
        "detection_model": "ch_PP-OCRv4_det",
        "recognition_model": "ch_PP-OCRv4_rec", 
        "direction_classifier": "ch_ppocr_mobile_v2.0_cls",
        "supported_languages": 80,
        "best_for": "general_multilingual"
    },
    "english_optimized": {
        "detection_model": "en_PP-OCRv3_det",
        "recognition_model": "en_PP-OCRv3_rec",
        "direction_classifier": "ch_ppocr_mobile_v2.0_cls", 
        "supported_languages": 1,
        "best_for": "english_accuracy"
    },
    "chinese_optimized": {
        "detection_model": "ch_PP-OCRv4_det",
        "recognition_model": "ch_PP-OCRv4_rec",
        "direction_classifier": "ch_ppocr_mobile_v2.0_cls",
        "supported_languages": 2,
        "best_for": "chinese_traditional_simplified"
    },
    "fast_mobile": {
        "detection_model": "ch_ppocr_mobile_v2.0_det",
        "recognition_model": "ch_ppocr_mobile_v2.0_rec",
        "direction_classifier": "ch_ppocr_mobile_v2.0_cls",
        "supported_languages": 80,
        "best_for": "mobile_realtime"
    }
}

# Language code mappings for PaddleOCR
LANGUAGE_MAPPINGS = {
    SupportedLanguage.ENGLISH: "en",
    SupportedLanguage.CHINESE_SIMPLIFIED: "ch", 
    SupportedLanguage.CHINESE_TRADITIONAL: "chinese_cht",
    SupportedLanguage.JAPANESE: "japan",
    SupportedLanguage.KOREAN: "korean",
    SupportedLanguage.RUSSIAN: "ru",
    SupportedLanguage.SPANISH: "es",
    SupportedLanguage.FRENCH: "fr",
    SupportedLanguage.GERMAN: "german",
    SupportedLanguage.ITALIAN: "it",
    SupportedLanguage.PORTUGUESE: "pt",
    SupportedLanguage.ARABIC: "ar",
    SupportedLanguage.HINDI: "hi",
    SupportedLanguage.THAI: "th",
    SupportedLanguage.VIETNAMESE: "vi"
}

# Default configuration
DEFAULT_TEXT_EXTRACTION_CONFIG = {
    "model_name": "multilingual",
    "use_gpu": True,
    "confidence_threshold": 0.5,
    "use_angle_cls": True,
    "use_direction_classify": True,
    "lang": "en",
    "det_algorithm": "DB",
    "rec_algorithm": "SVTR_LCNet",
    "cls_algorithm": "MV3",
    "show_log": False,
    "max_text_length": 25000
}