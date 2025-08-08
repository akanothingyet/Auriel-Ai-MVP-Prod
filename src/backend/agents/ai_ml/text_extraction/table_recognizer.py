"""
Table Structure Recognition Module - Checkpoint 9.6
Advanced table detection and structure analysis for text extraction
"""

import logging
import asyncio
from typing import List, Dict, Tuple, Optional
import numpy as np
import cv2

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    logging.warning("pandas not available for table analysis")

from .text_extraction_models import (
    TableStructure, TableCell, TableCellType, DetectedText, TextBoundingBox
)

logger = logging.getLogger(__name__)


class TableStructureRecognizer:
    """
    Advanced table structure recognition system
    
    Features:
    - Automatic table detection in images
    - Cell boundary detection
    - Header row identification
    - Table structure reconstruction
    - Multi-format export (CSV, HTML, JSON)
    """
    
    def __init__(self):
        self.initialized = False
        
        # Table detection parameters
        self.min_table_area = 10000  # Minimum table area in pixels
        self.min_cell_area = 500     # Minimum cell area in pixels
        self.line_thickness_threshold = 2
        self.cell_padding = 5
        
        # Morphological kernels for line detection
        self.horizontal_kernel = None
        self.vertical_kernel = None
        
    async def initialize(self, use_gpu: bool = True) -> None:
        """Initialize table recognition system"""
        # Create morphological kernels for line detection
        self.horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
        self.vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
        
        self.initialized = True
        logger.info("Table structure recognizer initialized successfully")
        
    async def extract_tables(
        self, 
        image: np.ndarray, 
        detected_texts: List[DetectedText]
    ) -> List[TableStructure]:
        """
        Extract table structures from image and associated detected text
        
        Args:
            image: Input image
            detected_texts: Previously detected text regions
            
        Returns:
            List of TableStructure objects
        """
        if not self.initialized:
            await self.initialize()
            
        try:
            # Detect potential table regions
            table_regions = await self._detect_table_regions(image)
            
            tables = []
            for region in table_regions:
                # Extract text within table region
                table_texts = self._get_texts_in_region(detected_texts, region)
                
                if len(table_texts) < 4:  # Need at least 2x2 table
                    continue
                    
                # Analyze table structure
                table_structure = await self._analyze_table_structure(
                    image, region, table_texts
                )
                
                if table_structure:
                    tables.append(table_structure)
                    
            logger.info(f"Extracted {len(tables)} table structures")
            return tables
            
        except Exception as e:
            logger.error(f"Table extraction failed: {e}")
            return []
            
    async def _detect_table_regions(self, image: np.ndarray) -> List[TextBoundingBox]:
        """Detect potential table regions in image"""
        try:
            # Convert to grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
                
            # Apply threshold to get binary image
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Detect horizontal lines
            horizontal_lines = cv2.morphologyEx(
                binary, cv2.MORPH_OPEN, self.horizontal_kernel, iterations=2
            )
            
            # Detect vertical lines  
            vertical_lines = cv2.morphologyEx(
                binary, cv2.MORPH_OPEN, self.vertical_kernel, iterations=2
            )
            
            # Combine horizontal and vertical lines to form table grid
            table_mask = cv2.addWeighted(horizontal_lines, 0.5, vertical_lines, 0.5, 0.0)
            
            # Apply morphological operations to connect nearby lines
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            table_mask = cv2.morphologyEx(table_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
            
            # Find contours of table regions
            contours, _ = cv2.findContours(
                table_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            table_regions = []
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                area = w * h
                
                # Filter by size and aspect ratio
                if area >= self.min_table_area and w > h * 0.5:
                    bbox = TextBoundingBox(
                        x1=float(x), y1=float(y),
                        x2=float(x + w), y2=float(y + h),
                        confidence=0.8  # High confidence for line-based detection
                    )
                    table_regions.append(bbox)
                    
            # Sort by area (largest first)
            table_regions.sort(key=lambda x: x.area, reverse=True)
            
            # Remove overlapping regions
            filtered_regions = []
            for region in table_regions:
                is_overlapping = False
                for existing in filtered_regions:
                    if self._calculate_overlap_ratio(region, existing) > 0.5:
                        is_overlapping = True
                        break
                if not is_overlapping:
                    filtered_regions.append(region)
                    
            return filtered_regions
            
        except Exception as e:
            logger.error(f"Table region detection failed: {e}")
            return []
            
    def _get_texts_in_region(
        self, 
        detected_texts: List[DetectedText], 
        region: TextBoundingBox
    ) -> List[DetectedText]:
        """Get all detected texts that fall within the table region"""
        table_texts = []
        
        for text in detected_texts:
            # Check if text center is within table region
            text_center_x = text.bbox.center_x
            text_center_y = text.bbox.center_y
            
            if (region.x1 <= text_center_x <= region.x2 and 
                region.y1 <= text_center_y <= region.y2):
                table_texts.append(text)
                
        return table_texts
        
    async def _analyze_table_structure(
        self,
        image: np.ndarray,
        region: TextBoundingBox,
        table_texts: List[DetectedText]
    ) -> Optional[TableStructure]:
        """Analyze the structure of detected table"""
        try:
            if not table_texts:
                return None
                
            # Sort texts by position (top to bottom, left to right)
            sorted_texts = sorted(table_texts, key=lambda x: (x.bbox.y1, x.bbox.x1))
            
            # Detect rows by grouping texts with similar Y coordinates
            rows = self._group_into_rows(sorted_texts)
            if len(rows) < 2:
                return None
                
            # Detect columns by analyzing X positions
            columns = self._detect_columns(rows)
            if len(columns) < 2:
                return None
                
            # Create table cells
            table_cells = []
            for row_idx, row_texts in enumerate(rows):
                cell_row = []
                for col_idx in range(len(columns)):
                    # Find text in this cell position
                    cell_text = self._find_cell_text(row_texts, columns, col_idx)
                    
                    # Determine cell type
                    cell_type = TableCellType.HEADER if row_idx == 0 else TableCellType.DATA
                    
                    # Create cell
                    cell = TableCell(
                        text=cell_text.text if cell_text else "",
                        bbox=cell_text.bbox if cell_text else self._create_empty_cell_bbox(
                            region, row_idx, col_idx, len(rows), len(columns)
                        ),
                        confidence=cell_text.confidence if cell_text else 0.0,
                        row=row_idx,
                        column=col_idx,
                        cell_type=cell_type
                    )
                    cell_row.append(cell)
                    
                table_cells.append(cell_row)
                
            # Calculate overall table confidence
            all_confidences = [
                cell.confidence for row in table_cells for cell in row if cell.confidence > 0
            ]
            avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
            
            # Create table structure
            table_structure = TableStructure(
                cells=table_cells,
                bbox=region,
                confidence=avg_confidence,
                rows=len(rows),
                columns=len(columns),
                has_header=True,  # Assume first row is header
                table_type="standard"
            )
            
            return table_structure
            
        except Exception as e:
            logger.error(f"Table structure analysis failed: {e}")
            return None
            
    def _group_into_rows(self, sorted_texts: List[DetectedText]) -> List[List[DetectedText]]:
        """Group texts into rows based on Y coordinates"""
        if not sorted_texts:
            return []
            
        rows = []
        current_row = [sorted_texts[0]]
        row_y = sorted_texts[0].bbox.center_y
        
        # Group texts with similar Y coordinates into rows
        y_tolerance = 20  # Pixel tolerance for row grouping
        
        for text in sorted_texts[1:]:
            text_y = text.bbox.center_y
            
            if abs(text_y - row_y) <= y_tolerance:
                # Same row
                current_row.append(text)
            else:
                # New row
                if current_row:
                    # Sort current row by X coordinate
                    current_row.sort(key=lambda x: x.bbox.x1)
                    rows.append(current_row)
                
                current_row = [text]
                row_y = text_y
                
        # Add final row
        if current_row:
            current_row.sort(key=lambda x: x.bbox.x1)
            rows.append(current_row)
            
        return rows
        
    def _detect_columns(self, rows: List[List[DetectedText]]) -> List[float]:
        """Detect column boundaries from row data"""
        if not rows:
            return []
            
        # Collect all X coordinates
        x_positions = []
        for row in rows:
            for text in row:
                x_positions.append(text.bbox.x1)
                x_positions.append(text.bbox.x2)
                
        x_positions.sort()
        
        # Find column boundaries by clustering X positions
        columns = []
        current_cluster = [x_positions[0]]
        cluster_tolerance = 30  # Pixel tolerance for column clustering
        
        for x in x_positions[1:]:
            if x - current_cluster[-1] <= cluster_tolerance:
                current_cluster.append(x)
            else:
                # New column boundary
                column_x = sum(current_cluster) / len(current_cluster)
                columns.append(column_x)
                current_cluster = [x]
                
        # Add final column
        if current_cluster:
            column_x = sum(current_cluster) / len(current_cluster)
            columns.append(column_x)
            
        return columns
        
    def _find_cell_text(
        self, 
        row_texts: List[DetectedText], 
        columns: List[float], 
        col_idx: int
    ) -> Optional[DetectedText]:
        """Find text that belongs to specific cell"""
        if col_idx >= len(columns) - 1:
            return None
            
        col_start = columns[col_idx]
        col_end = columns[col_idx + 1] if col_idx + 1 < len(columns) else float('inf')
        
        # Find text whose center falls within column boundaries
        for text in row_texts:
            text_center_x = text.bbox.center_x
            if col_start <= text_center_x < col_end:
                return text
                
        return None
        
    def _create_empty_cell_bbox(
        self,
        table_region: TextBoundingBox,
        row_idx: int,
        col_idx: int,
        total_rows: int,
        total_cols: int
    ) -> TextBoundingBox:
        """Create bounding box for empty cell"""
        row_height = table_region.height / total_rows
        col_width = table_region.width / total_cols
        
        x1 = table_region.x1 + (col_idx * col_width)
        y1 = table_region.y1 + (row_idx * row_height)
        x2 = x1 + col_width
        y2 = y1 + row_height
        
        return TextBoundingBox(x1=x1, y1=y1, x2=x2, y2=y2, confidence=0.0)
        
    def _calculate_overlap_ratio(self, bbox1: TextBoundingBox, bbox2: TextBoundingBox) -> float:
        """Calculate overlap ratio between two bounding boxes"""
        # Calculate intersection
        x1 = max(bbox1.x1, bbox2.x1)
        y1 = max(bbox1.y1, bbox2.y1)
        x2 = min(bbox1.x2, bbox2.x2)
        y2 = min(bbox1.y2, bbox2.y2)
        
        if x2 <= x1 or y2 <= y1:
            return 0.0  # No overlap
            
        intersection_area = (x2 - x1) * (y2 - y1)
        bbox1_area = bbox1.area
        bbox2_area = bbox2.area
        
        union_area = bbox1_area + bbox2_area - intersection_area
        
        return intersection_area / union_area if union_area > 0 else 0.0
        
    def export_table_to_dataframe(self, table: TableStructure) -> Optional[object]:
        """Export table to pandas DataFrame"""
        if not PANDAS_AVAILABLE:
            logger.warning("pandas not available for DataFrame export")
            return None
            
        try:
            # Extract data from table cells
            data = []
            headers = []
            
            for row_idx, row in enumerate(table.cells):
                row_data = []
                for cell in row:
                    if row_idx == 0 and table.has_header:
                        headers.append(cell.text)
                    else:
                        row_data.append(cell.text)
                        
                if row_data:  # Skip header row
                    data.append(row_data)
                    
            # Create DataFrame
            df = pd.DataFrame(data, columns=headers if headers else None)
            return df
            
        except Exception as e:
            logger.error(f"DataFrame export failed: {e}")
            return None
            
    def validate_table_structure(self, table: TableStructure) -> Dict[str, any]:
        """Validate table structure and return quality metrics"""
        metrics = {
            "is_valid": True,
            "warnings": [],
            "row_consistency": True,
            "column_consistency": True,
            "cell_completeness": 0.0,
            "average_confidence": 0.0
        }
        
        try:
            # Check row consistency
            expected_cols = len(table.cells[0]) if table.cells else 0
            for i, row in enumerate(table.cells):
                if len(row) != expected_cols:
                    metrics["row_consistency"] = False
                    metrics["warnings"].append(f"Row {i} has {len(row)} columns, expected {expected_cols}")
                    
            # Check cell completeness
            total_cells = table.rows * table.columns
            filled_cells = sum(1 for row in table.cells for cell in row if cell.text.strip())
            metrics["cell_completeness"] = filled_cells / total_cells if total_cells > 0 else 0.0
            
            # Calculate average confidence
            all_confidences = [cell.confidence for row in table.cells for cell in row]
            metrics["average_confidence"] = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
            
            # Overall validity check
            if not metrics["row_consistency"] or metrics["cell_completeness"] < 0.3:
                metrics["is_valid"] = False
                
        except Exception as e:
            logger.error(f"Table validation failed: {e}")
            metrics["is_valid"] = False
            metrics["warnings"].append(f"Validation error: {str(e)}")
            
        return metrics