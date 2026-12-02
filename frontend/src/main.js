import { createApp } from 'vue'
import {
  NAlert,
  NButton,
  NCard,
  NCollapse,
  NCollapseItem,
  NConfigProvider,
  NDataTable,
  NDescriptions,
  NDescriptionsItem,
  NEmpty,
  NH1,
  NInput,
  NMessageProvider,
  NPageHeader,
  NSpace,
  NSpin,
  NStatistic,
  NTag,
  NText
} from 'naive-ui'
import App from './App.vue'

// 显式逐个注册，不用 naive-ui 的 create()：
// create() 在 vite 预构建 + vue 3.5 组合下 install 不生效（页面组件全部解析不到），
// 见 AI-Coding-过程记录 §16.5。
const app = createApp(App)

const components = {
  NAlert,
  NButton,
  NCard,
  NCollapse,
  NCollapseItem,
  NConfigProvider,
  NDataTable,
  NDescriptions,
  NDescriptionsItem,
  NEmpty,
  NH1,
  NInput,
  NMessageProvider,
  NPageHeader,
  NSpace,
  NSpin,
  NStatistic,
  NTag,
  NText
}

for (const [name, comp] of Object.entries(components)) {
  app.component(name, comp)
}

app.mount('#app')
