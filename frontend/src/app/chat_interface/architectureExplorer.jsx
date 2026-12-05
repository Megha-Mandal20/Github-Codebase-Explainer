"use client";

import "@xyflow/react/dist/style.css";
import { ReactFlow } from "@xyflow/react";

export function ArchitectureExplorer({ nodes = [], edges = [] }) {

    console.log("ARCHITECTURE NODES:", nodes);
    console.log("ARCHITECTURE EDGES:", edges);

    console.log(
        "INVALID NODES:",
        nodes.filter(
            node =>
                !node ||
                !node.position ||
                typeof node.position.x !== "number" ||
                typeof node.position.y !== "number"
        )
    );

    return (
        <div style={{ width: "100%", height: "100%" }}>
            <ReactFlow
                nodes={nodes}
                edges={edges}
                fitView
            />
        </div>
    );
}