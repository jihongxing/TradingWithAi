/**
 * i18n Configuration / 国际化配置
 */
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import LanguageDetector from 'i18next-browser-languagedetector'
import HttpBackend from 'i18next-http-backend'

i18n
  .use(HttpBackend)
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    fallbackLng: 'zh-CN',
    supportedLngs: ['zh-CN', 'en-US'],
    // Map 'en' to 'en-US' / 将 'en' 映射到 'en-US'
    nonExplicitSupportedLngs: true,
    load: 'currentOnly',
    debug: false, // Disable debug in dev to reduce console noise / 禁用调试以减少控制台噪音
    interpolation: {
      escapeValue: false,
    },
    backend: {
      loadPath: '/locales/{{lng}}/translation.json',
    },
    detection: {
      order: ['localStorage', 'navigator'],
      caches: ['localStorage'],
      convertDetectedLanguage: (lng: string) => {
        // Convert 'en' to 'en-US', 'zh' to 'zh-CN' / 转换语言代码
        if (lng === 'en' || lng.startsWith('en-')) return 'en-US'
        if (lng === 'zh' || lng.startsWith('zh-')) return 'zh-CN'
        return lng
      },
    },
  })

export default i18n
