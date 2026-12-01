/// <reference types="jest" />
import { auditDataOpsRepository } from "@/lib/dataops-audit";
import type { GitHubTreeItem } from "@/lib/types";

describe("dataops-stream-001 emitter logic", () => {
  it("passes when no streaming evidence is present", () => {
    const treeItems: GitHubTreeItem[] = [
      { path: "README.md", type: "blob", size: 100 },
      { path: "models/", type: "tree" },
      { path: "models/marts/dim_customer.sql", type: "blob", size: 500 },
      { path: "dbt_project.yml", type: "blob", size: 300 },
    ];

    const report = auditDataOpsRepository(treeItems);
    const streamCheck = report.checks.find(
      (c) => c.ruleId === "dataops-stream-001"
    );

    expect(streamCheck).toBeDefined();
    expect(streamCheck?.status).toBe("pass");
  });

  it("fails when streaming evidence is present but no schema IDL exists", () => {
    const treeItems: GitHubTreeItem[] = [
      { path: "README.md", type: "blob", size: 100 },
      { path: "src/", type: "tree" },
      { path: "src/kafka/consumer.py", type: "blob", size: 800 },
      { path: "src/kafka/producer.py", type: "blob", size: 600 },
      { path: "dbt_project.yml", type: "blob", size: 300 },
      // No schemas/*.proto or events/*.avsc
    ];

    const report = auditDataOpsRepository(treeItems);
    const streamCheck = report.checks.find(
      (c) => c.ruleId === "dataops-stream-001"
    );

    expect(streamCheck).toBeDefined();
    expect(streamCheck?.status).toBe("fail");
    expect(streamCheck?.affectedFiles).toEqual([
      "src/kafka/consumer.py",
      "src/kafka/producer.py",
    ]);
  });

  it("passes when streaming evidence is present and schema IDL exists", () => {
    const treeItems: GitHubTreeItem[] = [
      { path: "README.md", type: "blob", size: 100 },
      { path: "src/", type: "tree" },
      { path: "src/kinesis/stream_handler.py", type: "blob", size: 700 },
      { path: "schemas/", type: "tree" },
      { path: "schemas/event.proto", type: "blob", size: 400 },
      { path: "dbt_project.yml", type: "blob", size: 300 },
    ];

    const report = auditDataOpsRepository(treeItems);
    const streamCheck = report.checks.find(
      (c) => c.ruleId === "dataops-stream-001"
    );

    expect(streamCheck).toBeDefined();
    expect(streamCheck?.status).toBe("pass");
  });
});
