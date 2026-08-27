import os

def generate_loc_report():
    """Crawls the project directory and counts production Lines of Code (LOC) by type."""
    exclude_dirs = {
        "tests", "venv", ".git", ".idea", ".gemini", "instance", "backups", "uploads", 
        "__pycache__", ".pytest_cache"
    }
    
    extensions = {
        ".py": "Python Backend",
        ".html": "HTML Templates",
        ".css": "CSS Stylesheets",
        ".js": "JavaScript Frontend",
        ".txt": "Text Configs",
        ".md": "Documentation"
    }
    
    total_loc = 0
    file_counts = {}
    loc_by_type = {}
    details = []
    
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    
    for root, dirs, files in os.walk(base_dir):
        # Filter directories inline to skip walking them
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        
        # Check if the current root directory path is inside an excluded directory
        parts = os.path.split(root)
        if any(p in exclude_dirs for p in parts):
            continue
            
        for file in files:
            file_path = os.path.join(root, file)
            _, ext = os.path.splitext(file)
            
            if ext in extensions:
                type_label = extensions[ext]
                
                # Check for other specific exclusions (e.g. test files in scripts or main folder)
                if file.startswith("test_") or file.endswith("_test.py"):
                    continue
                    
                line_count = 0
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            # We can choose to count all lines or only non-empty lines
                            # Here we count all lines as is typical for standard LOC metrics
                            line_count += 1
                except Exception:
                    continue
                    
                total_loc += line_count
                file_counts[type_label] = file_counts.get(type_label, 0) + 1
                loc_by_type[type_label] = loc_by_type.get(type_label, 0) + line_count
                
                rel_path = os.path.relpath(file_path, base_dir)
                details.append((rel_path, type_label, line_count))
                
    # Sort files by line count descending
    details.sort(key=lambda x: x[2], reverse=True)
    
    # Print formatted report
    print("=================================================================")
    print("               CAREFLOW PRODUCTION LOC REPORT                     ")
    print("=================================================================")
    print(f"{'File Type':<25} | {'File Count':<10} | {'Total LOC':<12}")
    print("-----------------------------------------------------------------")
    for t_label in sorted(extensions.values()):
        count = file_counts.get(t_label, 0)
        loc = loc_by_type.get(t_label, 0)
        print(f"{t_label:<25} | {count:<10} | {loc:<12}")
    print("-----------------------------------------------------------------")
    print(f"{'TOTAL PRODUCTION':<25} | {sum(file_counts.values()):<10} | {total_loc:<12}")
    print("=================================================================\n")
    
    print("Top 15 Largest Production Files by LOC:")
    print("-----------------------------------------------------------------")
    for rel_path, t_label, lines in details[:15]:
        print(f"{rel_path:<45} | {lines:<8} lines ({t_label})")
    print("=================================================================")

if __name__ == "__main__":
    generate_loc_report()
