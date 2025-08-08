#!/usr/bin/env python3
"""
Duplicate Content Detection Test
Checks for duplicate content across documentation files.
"""

import os
import re
import sys
import hashlib
from pathlib import Path
from typing import List, Dict, Set, Tuple
from collections import defaultdict
import difflib

class DuplicateContentDetector:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.min_chunk_size = 100  # Minimum characters for a meaningful chunk
        self.similarity_threshold = 0.85  # 85% similarity threshold
        
    def find_all_markdown_files(self) -> List[Path]:
        """Find all markdown files in the repository."""
        return list(self.root_dir.glob('**/*.md'))
    
    def extract_content_chunks(self, file_path: Path) -> Dict[str, List[Tuple[int, str]]]:
        """Extract meaningful content chunks from a markdown file."""
        chunks = {
            'paragraphs': [],
            'code_blocks': [],
            'sections': [],
            'lists': []
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
            
            # Extract paragraphs
            current_paragraph = []
            line_start = 0
            
            for i, line in enumerate(lines):
                stripped = line.strip()
                
                # Section headers
                if stripped.startswith('#'):
                    if current_paragraph:
                        para_text = '\n'.join(current_paragraph)
                        if len(para_text) >= self.min_chunk_size:
                            chunks['paragraphs'].append((line_start, para_text))
                        current_paragraph = []
                    
                    # Store section with its content
                    section_content = self._get_section_content(lines, i)
                    if len(section_content) >= self.min_chunk_size:
                        chunks['sections'].append((i + 1, section_content))
                
                # Code blocks
                elif stripped.startswith('```'):
                    if current_paragraph:
                        para_text = '\n'.join(current_paragraph)
                        if len(para_text) >= self.min_chunk_size:
                            chunks['paragraphs'].append((line_start, para_text))
                        current_paragraph = []
                    
                    # Extract code block
                    code_block, end_line = self._extract_code_block(lines, i)
                    if code_block and len(code_block) >= self.min_chunk_size:
                        chunks['code_blocks'].append((i + 1, code_block))
                
                # Lists
                elif stripped.startswith(('-', '*', '1.', '2.', '3.')):
                    if not current_paragraph:
                        line_start = i + 1
                    current_paragraph.append(line)
                
                # Regular text
                elif stripped:
                    if not current_paragraph:
                        line_start = i + 1
                    current_paragraph.append(line)
                
                # Empty line - end of paragraph
                elif not stripped and current_paragraph:
                    para_text = '\n'.join(current_paragraph)
                    if len(para_text) >= self.min_chunk_size:
                        chunks['paragraphs'].append((line_start, para_text))
                    current_paragraph = []
            
            # Don't forget the last paragraph
            if current_paragraph:
                para_text = '\n'.join(current_paragraph)
                if len(para_text) >= self.min_chunk_size:
                    chunks['paragraphs'].append((line_start, para_text))
        
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
        
        return chunks
    
    def _get_section_content(self, lines: List[str], start_idx: int) -> str:
        """Get all content under a section header."""
        section_level = len(lines[start_idx].split()[0])  # Number of # characters
        content = [lines[start_idx]]
        
        for i in range(start_idx + 1, len(lines)):
            line = lines[i].strip()
            # Stop at next section of same or higher level
            if line.startswith('#'):
                next_level = len(line.split()[0])
                if next_level <= section_level:
                    break
            content.append(lines[i])
        
        return '\n'.join(content)
    
    def _extract_code_block(self, lines: List[str], start_idx: int) -> Tuple[str, int]:
        """Extract a code block starting at the given index."""
        code_lines = []
        
        for i in range(start_idx + 1, len(lines)):
            if lines[i].strip().startswith('```'):
                return '\n'.join(code_lines), i
            code_lines.append(lines[i])
        
        return '', start_idx
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity ratio between two text chunks."""
        # Normalize whitespace
        text1 = ' '.join(text1.split())
        text2 = ' '.join(text2.split())
        
        # Use sequence matcher for similarity
        matcher = difflib.SequenceMatcher(None, text1, text2)
        return matcher.ratio()
    
    def find_exact_duplicates(self, all_files: List[Path]) -> Dict[str, List[Tuple[Path, int]]]:
        """Find exact duplicate content across files."""
        content_hashes = defaultdict(list)
        
        for file_path in all_files:
            chunks = self.extract_content_chunks(file_path)
            
            for chunk_type, chunk_list in chunks.items():
                for line_num, content in chunk_list:
                    # Create hash of normalized content
                    normalized = ' '.join(content.split())
                    content_hash = hashlib.md5(normalized.encode()).hexdigest()
                    
                    content_hashes[content_hash].append({
                        'file': file_path,
                        'line': line_num,
                        'type': chunk_type,
                        'content': content[:200] + '...' if len(content) > 200 else content
                    })
        
        # Filter to only duplicates
        duplicates = {
            hash_val: locations 
            for hash_val, locations in content_hashes.items() 
            if len(locations) > 1
        }
        
        return duplicates
    
    def find_similar_content(self, all_files: List[Path]) -> List[Dict]:
        """Find similar (but not exact) content across files."""
        similar_content = []
        all_chunks = []
        
        # Collect all chunks with metadata
        for file_path in all_files:
            chunks = self.extract_content_chunks(file_path)
            for chunk_type, chunk_list in chunks.items():
                for line_num, content in chunk_list:
                    all_chunks.append({
                        'file': file_path,
                        'line': line_num,
                        'type': chunk_type,
                        'content': content
                    })
        
        # Compare chunks pairwise (optimize for large sets)
        for i in range(len(all_chunks)):
            for j in range(i + 1, len(all_chunks)):
                chunk1 = all_chunks[i]
                chunk2 = all_chunks[j]
                
                # Skip if same file
                if chunk1['file'] == chunk2['file']:
                    continue
                
                # Skip if very different lengths
                len1, len2 = len(chunk1['content']), len(chunk2['content'])
                if max(len1, len2) / min(len1, len2) > 2:
                    continue
                
                # Calculate similarity
                similarity = self.calculate_similarity(chunk1['content'], chunk2['content'])
                
                if similarity >= self.similarity_threshold:
                    similar_content.append({
                        'similarity': similarity,
                        'file1': chunk1['file'],
                        'line1': chunk1['line'],
                        'type1': chunk1['type'],
                        'content1': chunk1['content'][:100] + '...',
                        'file2': chunk2['file'],
                        'line2': chunk2['line'],
                        'type2': chunk2['type'],
                        'content2': chunk2['content'][:100] + '...'
                    })
        
        # Sort by similarity
        similar_content.sort(key=lambda x: x['similarity'], reverse=True)
        
        return similar_content
    
    def find_redundant_files(self, all_files: List[Path]) -> List[Tuple[Path, Path, float]]:
        """Find files that are largely redundant with each other."""
        redundant_pairs = []
        
        for i in range(len(all_files)):
            for j in range(i + 1, len(all_files)):
                file1, file2 = all_files[i], all_files[j]
                
                try:
                    with open(file1, 'r', encoding='utf-8') as f:
                        content1 = f.read()
                    with open(file2, 'r', encoding='utf-8') as f:
                        content2 = f.read()
                    
                    # Skip very small files
                    if len(content1) < 100 or len(content2) < 100:
                        continue
                    
                    similarity = self.calculate_similarity(content1, content2)
                    
                    if similarity >= 0.7:  # 70% threshold for file-level similarity
                        redundant_pairs.append((file1, file2, similarity))
                
                except Exception:
                    continue
        
        # Sort by similarity
        redundant_pairs.sort(key=lambda x: x[2], reverse=True)
        
        return redundant_pairs


def main():
    # Get the root directory
    root_dir = Path(__file__).parent.parent.parent
    
    print(f"Detecting duplicate content in: {root_dir}")
    print("=" * 60)
    
    detector = DuplicateContentDetector(root_dir)
    all_files = detector.find_all_markdown_files()
    
    print(f"Analyzing {len(all_files)} markdown files...")
    
    # Find exact duplicates
    print("\n🔍 Finding exact duplicates...")
    exact_duplicates = detector.find_exact_duplicates(all_files)
    
    # Find similar content
    print("🔍 Finding similar content...")
    similar_content = detector.find_similar_content(all_files)
    
    # Find redundant files
    print("🔍 Finding redundant files...")
    redundant_files = detector.find_redundant_files(all_files)
    
    # Print results
    print(f"\n📊 Duplicate Content Detection Results")
    print("=" * 60)
    
    # Exact duplicates
    if exact_duplicates:
        print(f"\n❌ Found {len(exact_duplicates)} exact content duplicates:\n")
        
        for i, (hash_val, locations) in enumerate(list(exact_duplicates.items())[:5]):
            print(f"Duplicate #{i+1} (found in {len(locations)} locations):")
            for loc in locations[:3]:  # Show first 3 locations
                rel_path = loc['file'].relative_to(root_dir)
                print(f"  - {rel_path}:{loc['line']} ({loc['type']})")
                print(f"    Content: {loc['content'][:80]}...")
            if len(locations) > 3:
                print(f"  ... and {len(locations) - 3} more locations")
            print()
        
        if len(exact_duplicates) > 5:
            print(f"... and {len(exact_duplicates) - 5} more duplicate groups")
    else:
        print("\n✅ No exact content duplicates found!")
    
    # Similar content
    if similar_content:
        print(f"\n⚠️  Found {len(similar_content)} similar content chunks:\n")
        
        for item in similar_content[:5]:  # Show top 5
            file1 = item['file1'].relative_to(root_dir)
            file2 = item['file2'].relative_to(root_dir)
            print(f"Similar content ({item['similarity']:.1%} match):")
            print(f"  1. {file1}:{item['line1']} ({item['type1']})")
            print(f"     {item['content1']}")
            print(f"  2. {file2}:{item['line2']} ({item['type2']})")
            print(f"     {item['content2']}")
            print()
        
        if len(similar_content) > 5:
            print(f"... and {len(similar_content) - 5} more similar content chunks")
    
    # Redundant files
    if redundant_files:
        print(f"\n📄 Found {len(redundant_files)} potentially redundant file pairs:\n")
        
        for file1, file2, similarity in redundant_files[:5]:
            rel_path1 = file1.relative_to(root_dir)
            rel_path2 = file2.relative_to(root_dir)
            print(f"  {similarity:.1%} similar:")
            print(f"    - {rel_path1}")
            print(f"    - {rel_path2}")
            print()
        
        if len(redundant_files) > 5:
            print(f"... and {len(redundant_files) - 5} more redundant file pairs")
    
    # Summary and recommendations
    print("\n💡 Recommendations:")
    print("-" * 40)
    
    if exact_duplicates:
        print("  1. Review and consolidate exact duplicate content")
        print("  2. Use references/links instead of copying content")
    
    if similar_content:
        print("  3. Review similar content for consolidation opportunities")
        print("  4. Consider creating shared reference sections")
    
    if redundant_files:
        print("  5. Consider merging highly similar files")
        print("  6. Archive or remove redundant documentation")
    
    if not (exact_duplicates or similar_content or redundant_files):
        print("  ✨ Documentation has minimal duplication - well organized!")
    
    # Return exit code based on exact duplicates only
    return 1 if exact_duplicates else 0


if __name__ == "__main__":
    sys.exit(main())