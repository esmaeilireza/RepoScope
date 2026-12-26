import * as fs from 'fs';
import * as path from 'path';

describe('Week 6: IIoT Cross-Vendor Mapping Gate', () => {
  const fixturePath = path.resolve(__dirname, '../broken-iiot/sample_cross_vendor.csv');

  it('verifies cross-vendor fixture exists and is readable', () => {
    expect(fs.existsSync(fixturePath)).toBe(true);
    const content = fs.readFileSync(fixturePath, 'utf8');
    expect(content).toContain('VendorProtocol');
    expect(content).toContain('S7Comm');
  });

  it('detects cross-vendor mapping discrepancies (rule: iiot-plc-cross-vendor-mapping-001)', () => {
    const rawCsv = fs.readFileSync(fixturePath, 'utf8');
    const lines = rawCsv.trim().split('\n').slice(1);
    
    const records = lines.map(line => {
      const [tagName, vendorProtocol, registerAddress, mappedAsset] = line.split(',').map(s => s.trim());
      return { tagName, vendorProtocol, registerAddress, mappedAsset };
    });

    // Rule iiot-plc-cross-vendor-mapping-001 checks for unmapped or mismatched multi-vendor assets
    const unmappedCrossVendor = records.filter(r => 
      r.mappedAsset.toLowerCase().includes('unmapped') || !r.mappedAsset
    );

    expect(unmappedCrossVendor.length).toBeGreaterThan(0);
    expect(unmappedCrossVendor[0].vendorProtocol).toBe('S7Comm');
  });
});
