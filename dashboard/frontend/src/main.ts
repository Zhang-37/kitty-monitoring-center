import { createApp } from 'vue'
import './styles/theme.css'
import './styles/mobile.css'
import App from './App.vue'
import router from './router'

if (window.location.pathname.startsWith('/mobile')) {
  document.documentElement.classList.add('mobile-route')
  document.body.classList.add('mobile-route')
} else {
  document.documentElement.classList.add('desktop-route')
  document.body.classList.add('desktop-route')
}

createApp(App).use(router).mount('#app')
