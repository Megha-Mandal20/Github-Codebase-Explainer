import ast
import os


def extract_relationships(docs):
    nodes = []
    edges = []

    # Map actual file names to their complete paths
    file_map = {}

    # -----------------------------
    # 1. Create a node for each file
    # -----------------------------
    for doc in docs:
       source = doc.metadata.get("source", "")
       file_name = os.path.basename(source)

       if file_name:
         file_map[file_name] = source

         nodes.append({
            "id": source,
            "data": {
                "label": file_name
            },
            "position": {
                "x": (len(nodes) % 4) * 250,
                "y": (len(nodes) // 4) * 150
            }
            })
    
            
    seen_edges = set()

    for doc in docs:
              source = doc.metadata.get("source", "")

              if not source.endswith(".py"):
                  continue

              try:
                  tree = ast.parse(doc.page_content)
              except SyntaxError:
                  continue

              for node in ast.walk(tree):

                  if isinstance(node, ast.Import):
                      for alias in node.names:

                          imported_module = alias.name.split(".")[0]
                          target_file = imported_module + ".py"

                          if target_file in file_map:
                            target = file_map[target_file]

                            edge_id = f"{source}->{target}"

                            if edge_id not in seen_edges:
                               seen_edges.add(edge_id)

                               edges.append({
                                  "id": edge_id,
                                  "source": source,
                                  "target": target
                              })

                  elif isinstance(node, ast.ImportFrom):

                      if node.module:
                        imported_module = node.module.split(".")[0]
                        target_file = imported_module + ".py"

                        if target_file in file_map:
                          target = file_map[target_file]

                          edge_id = f"{source}->{target}"

                          if edge_id not in seen_edges:
                            seen_edges.add(edge_id)

                            edges.append({
                            "id": edge_id,
                            "source": source,
                            "target": target
                          })
   
    return {
        "nodes": nodes,
        "edges": edges
    }