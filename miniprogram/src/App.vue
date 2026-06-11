<script setup lang="ts">
import { onLaunch, onShow, onHide } from "@dcloudio/uni-app"
onLaunch(() => {
  console.log("App Launch — 烟叶病虫害检测小程序")
})
onShow(() => {
  console.log("App Show")
})
onHide(() => {
  console.log("App Hide")
})
</script>

<style>
/* 全局样式 */
page {
  background-color: #f5f7fa;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial,
    "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  font-size: 28rpx;
  color: #333;
  box-sizing: border-box;
}

view,
text,
image,
button {
  box-sizing: border-box;
}

button {
  margin: 0;
  padding: 0;
  border: none;
  border-radius: 0;
  line-height: inherit;
}

button::after {
  border: none;
}
</style>
