import { createApp } from 'vue'
import { create } from 'naive-ui'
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

const naive = create({
  components: [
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
  ]
})

createApp(App).use(naive).mount('#app')
