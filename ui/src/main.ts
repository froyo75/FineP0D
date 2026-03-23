import { createApp } from 'vue'
import { createPinia } from 'pinia'
import naive from 'naive-ui'
import { library } from '@fortawesome/fontawesome-svg-core'
import { FontAwesomeIcon } from '@fortawesome/vue-fontawesome'
import { faSun, faMoon } from '@fortawesome/free-solid-svg-icons'
import './assets/global.css'
import './assets/shared.css'
import './assets/components.css'
import App from './App.vue'

library.add(faSun, faMoon)

const app = createApp(App)

app.component('FontAwesomeIcon', FontAwesomeIcon)
app.use(createPinia())
app.use(naive)

app.mount('#app')
