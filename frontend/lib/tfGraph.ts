// Lightweight Terraform -> graph parser.
// Heuristic, not a full HCL parser: scans `resource "type" "name"` blocks and
// infers edges from references (other_type.other_name) inside each block.

export interface TfNode {
  id: string;            // type.name
  type: string;          // aws_vpc, aws_subnet, ...
  name: string;
  category: NodeCategory;
}

export interface TfEdge {
  source: string;
  target: string;
}

export type NodeCategory =
  | "network"
  | "compute"
  | "storage"
  | "database"
  | "security"
  | "lb"
  | "other";

const CATEGORY_RULES: [RegExp, NodeCategory][] = [
  [/vpc|subnet|route|gateway|nat|eip|internet/, "network"],
  [/instance|launch_template|autoscaling|ec2|vm/, "compute"],
  [/ebs|s3|volume|bucket|efs/, "storage"],
  [/db|rds|dynamodb|redis|elasticache/, "database"],
  [/security_group|iam|wafv2|secret|kms/, "security"],
  [/_lb|load_balancer|target_group|listener|alb/, "lb"],
];

function categorize(type: string): NodeCategory {
  for (const [re, cat] of CATEGORY_RULES) {
    if (re.test(type)) return cat;
  }
  return "other";
}

export function parseTerraform(files: Record<string, string>): {
  nodes: TfNode[];
  edges: TfEdge[];
} {
  const combined = Object.entries(files)
    .filter(([n]) => n.endsWith(".tf"))
    .map(([, c]) => c)
    .join("\n");

  const nodes: TfNode[] = [];
  const nodeIds = new Set<string>();

  // Match resource blocks: resource "type" "name" {
  const blockRe = /resource\s+"([a-z0-9_]+)"\s+"([a-zA-Z0-9_-]+)"\s*\{/g;
  const blocks: { id: string; type: string; name: string; start: number }[] = [];
  let m: RegExpExecArray | null;
  while ((m = blockRe.exec(combined)) !== null) {
    const id = `${m[1]}.${m[2]}`;
    blocks.push({ id, type: m[1], name: m[2], start: m.index });
    if (!nodeIds.has(id)) {
      nodeIds.add(id);
      nodes.push({ id, type: m[1], name: m[2], category: categorize(m[1]) });
    }
  }

  // For each block, grab its rough body (until the next block or EOF) and
  // look for references to other known resources.
  const edges: TfEdge[] = [];
  const seenEdge = new Set<string>();
  const refRe = /([a-z0-9_]+)\.([a-zA-Z0-9_-]+)/g;

  for (let i = 0; i < blocks.length; i++) {
    const body = combined.slice(
      blocks[i].start,
      i + 1 < blocks.length ? blocks[i + 1].start : combined.length
    );
    let r: RegExpExecArray | null;
    while ((r = refRe.exec(body)) !== null) {
      const ref = `${r[1]}.${r[2]}`;
      if (ref !== blocks[i].id && nodeIds.has(ref)) {
        const key = `${blocks[i].id}->${ref}`;
        if (!seenEdge.has(key)) {
          seenEdge.add(key);
          edges.push({ source: blocks[i].id, target: ref });
        }
      }
    }
  }

  return { nodes, edges };
}
