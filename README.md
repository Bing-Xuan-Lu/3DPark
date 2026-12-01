# 3D公園長椅

用 Blender Cycles 做的公園池畔長椅場景，做成可以「站在原地轉頭」的網頁：滑鼠左右移動（手機用手指拖曳）就能左右轉頭看。右上角可以切換白天／夜晚與晴天／陰天／雨天，共 6 種組合。樹葉隨風晃動、池裡有鴨子游動，雨天有雨絲、水面漣漪和樹枝滴水。

線上看：<https://bing-xuan-lu.github.io/3DPark/>

| 白天晴天 | 白天雨天 |
| --- | --- |
| ![白天晴天](result/day_sunny.jpg) | ![白天雨天](result/day_rainy.jpg) |
| **夜晚晴天** | **夜晚雨天** |
| ![夜晚晴天](result/night_sunny.jpg) | ![夜晚雨天](result/night_rainy.jpg) |

## 資料夾

| 資料夾 | 內容 |
| --- | --- |
| `web/` | 網頁（WebGL2、不用外部函式庫）：`index.html`、`css/style.css`、`js/main.js`；`images/` 是它讀的全景圖、遮罩、鴨子小圖 |
| `result/` | 上面 4 張網頁截圖（1920x1080，正前方視角） |
| `blender/` | 建場景與算圖用的 Python 腳本 |