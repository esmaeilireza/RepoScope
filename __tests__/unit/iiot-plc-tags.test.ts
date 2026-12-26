import * as fs from 'fs';
import * as path from 'path';

describe('Week 6: IIoT / PLC Tag Validation & Orphan Gate', () => {
  const fixturePath = path.resolve(__dirname, '../broken-iiot/sample_tags_orphan.csv');

  it('verifies broken-iiot fixture exists and is readable', () => {
    expect(fs.existsSync(fixturePath)).toBe(true);
    const content = fs.readFileSync(fixturePath, 'utf8');
    expect(content).toContain('TagName,DataType,RegisterAddress');
    expect(content).toContain('Unmapped_Valve');
  });

  it('detects orphan tags missing explicit mapping (rule: iiot-plc-register-orphan-001)', () => {
    const rawCsv = fs.readFileSync(fixturePath, 'utf8');
    const lines = rawCsv.trim().split('\n').slice(1);
    
    const records = lines.map(line => {
      const [tagName, dataType, registerAddress, description] = line.split(',').map(s => s.trim());
      return { tagName, dataType, registerAddress, description };
    });

    // Rule iiot-plc-register-orphan-001 flag criteria
    const orphanTags = records.filter(r => 
      !r.description || r.description.toLowerCase().includes('orphan') || r.description.toLowerCase().includes('unmapped')
    );

    expect(orphanTags.length).toBeGreaterThan(0);
    expect(orphanTags.some(t => t.tagName === 'Unmapped_Valve')).toBe(true);
  });
});
