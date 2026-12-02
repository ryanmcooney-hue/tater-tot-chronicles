const fs = require('fs');
const path = require('path');
const sharp = require('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/sharp');
(async () => {
  const panels = [];
  for (const [metric, left, top] of [['AVG',0,0],['OBP',0,320],['SLG',390,320],['OPS',757,320]]) {
    const input = await sharp(path.join(__dirname,`August-${metric}.svg`)).png().toBuffer();
    panels.push({input,left,top});
  }
  await sharp({create:{width:1120,height:550,channels:4,background:'#ffffff'}}).composite(panels).png().toFile(path.join(__dirname,'preview.png'));
})();
