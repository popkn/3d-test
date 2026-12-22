// 프레임 소7 50mm [플라스틱]
export default {
  id: 'frame-s5-plastic',
  name: '프레임 소7 50mm [플라스틱]',
  category: 'frame',
  productNo: 134,
  url: 'https://roboroboshop.com/product/detail.html?product_no=134&cate_no=194',
  size: { x: 50, y: 1.6, z: 8, estimated: false, note: '상품 페이지 공식 규격 50 × 8 × 1.6 mm' },
  specs: [
    ['크기', '50 × 8 × 1.6 mm'],
    ['구멍', '5개 (10mm 간격)'],
    ['재질', 'Plastic 1.6T'],
  ],
  function: '프레임과 프레임, 보드와 모터를 이어 붙이는 막대. 구멍이 10mm 간격이라 모든 로보로보 부품과 맞는다.',
  ports: [{ id: 'holes', type: 'M3 구멍', role: '프레임 · 보드 연결' }],
  mountHoles: {"boltAllowed": true, "types": ["M3"], "count": 5, "holes": [[-20, 1.6, 0, 0, 1, 0, "M3"], [-10, 1.6, 0, 0, 1, 0, "M3"], [0, 1.6, 0, 0, 1, 0, "M3"], [10, 1.6, 0, 0, 1, 0, "M3"], [20, 1.6, 0, 0, 1, 0, "M3"]], "otherMounts": []},
};
