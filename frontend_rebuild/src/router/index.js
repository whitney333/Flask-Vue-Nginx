import { createRouter, createWebHistory } from 'vue-router'
import { getAuth, onAuthStateChanged } from 'firebase/auth'
import { currentProfile } from "@/libs/current-profile.js";
import DashboardView from '@/views/Dashboard/DashboardView.vue'
import TrendingArtistsView from '@/views/TrendingArtists/TrendingArtistsView.vue'
import ArtistView from '@/views/TrendingArtists/ArtistView.vue'
import SNS_InstaView from '@/views/SNS/SNS_InstaView.vue'
import SNS_TiktokView from '@/views/SNS/SNS_TiktokView.vue'
import SNS_YoutubeView from '@/views/SNS/SNS_YoutubeView.vue'
import SNS_BilibiliView from '@/views/SNS/SNS_BilibiliView.vue'
import SNS_WeiboView from '@/views/SNS/SNS_WeiboView.vue'
import SNS_RednoteView from '@/views/SNS/SNS_RednoteView.vue'
import SNS_Layout from '@/layouts/SNS_Layout.vue'
import Auth_Layout from '@/layouts/Auth_Layout.vue'
import Work_MusicView from '@/views/Works/Work_MusicView.vue'
import LoginView from '@/views/Auth/LoginView.vue'
import Campaign_AnalyticsView from '@/views/Campaign/Campaign_AnalyticsView.vue'
import RegisterView from '@/views/Auth/RegisterView.vue'
import RegisterDetailsView from '@/views/Auth/RegisterDetailsView.vue'
import Works_Layout from '@/layouts/Works_Layout.vue'
import Work_DramaView from '@/views/Works/Work_DramaView.vue'
import Campaign_PostsView from '@/views/Campaign/Campaign_PostsView.vue'
import Campaign_CreatePostView from '@/views/Campaign/Campaign_CreatePostView.vue'
import Campaign_OfflineListView from '@/views/Campaign/Campaign_OfflineListView.vue'
import Campaign_OfflineDetailView from '@/views/Campaign/Campaign_OfflineDetailView.vue'
import Campaign_Layout from '@/layouts/Campaign_Layout.vue'
import ProfileView from "@/views/Auth/ProfileView.vue";
import ComingSoonView from "@/views/Campaign/Coming_SoonView.vue"
import Admin_Layout from "@/layouts/Admin_Layout.vue"
import Admin_CampaignView from "@/views/Admin/AdminCampaignsView.vue"
import Admin_OfflineEventView from "@/views/Admin/Admin_OfflineEventView.vue";
import Admin_EventDetailView from "@/views/Admin/Admin_EventDetailView.vue";
import Admin_UserView from "@/views/Admin/AdminUsersView.vue"
import Admin_TenantView from "@/views/Admin/AdminTenantsView.vue"
import Admin_ArtistView from "@/views/Admin/AdminArtistsView.vue"
import Admin_DramaView from "@/views/Admin/AdminDramasView.vue";
import Payment_SuccessView from "@/views/Payment/Payment_successView.vue"
import Admin_CampaignLayout from "@/layouts/Admin_CampaignLayout.vue";
import Share_EventReportView from "@/views/Share/Share_EventReportView.vue";


const routes = [
    // Public artist share link: no login, no app chrome; the token is a credential,
    // so analytics only ever see the route pattern (see main.js).
    {
        path: '/share/events/:token',
        name: 'ShareEventReport',
        component: Share_EventReportView,
        meta: { public: true },
    },
    {
        path: '/',
        name: '',
        redirect: { path: "/dashboard" },
        component: DashboardView,  meta: {requireAuth: true,}},
    {
        path: '/dashboard',
        name: 'Dashboard',
        component: DashboardView,
        meta: { requireAuth: true }
    },
    {
        path: '/auth',
        name: 'Auth',
        component: Auth_Layout,
        children: [
            { path: 'login', name: 'Login', component: LoginView },
            { path: 'register', name: 'Create Account', component: RegisterView},
            { path: 'register/details', name: 'Account Details', component: RegisterDetailsView, meta: { requireAuth: true, }}
        ]
    },
    {
        path: '/profile',
        name: 'User Profile',
        component: ProfileView ,
        meta: { requireAuth: true}
    },
    {
        path: '/:pathMatch(.*)*',
        redirect: '/dashboard'
    },
    {
        path: '/sns',
        name: 'Sns',
        component: SNS_Layout,
        redirect: { name: 'Instagram' },
        meta: { requireAuth: true },
        children: [
            { path: 'instagram', name: 'Instagram', component: SNS_InstaView, meta: { requireAuth: true,}},
            { path: 'youtube', name: 'Youtube', component: SNS_YoutubeView, meta: { requireAuth: true,}},
            { path: 'tiktok', name: 'TikTok', component: SNS_TiktokView, meta: { requireAuth: true, }},
            { path: 'bilibili', name: 'Bilibili', component: SNS_BilibiliView, meta: { requireAuth: true,}},
            { path: 'weibo', name: 'Weibo', component: SNS_WeiboView, meta: { requireAuth: true,}},
            { path: 'rednote', name: 'Rednote', component: SNS_RednoteView, meta: { requireAuth: true,}},
        ],
    },
    {
        path: '/works',
        name: 'Works',
        component: Works_Layout,
        redirect: { name: 'Works Music' },
        meta: { requireAuth: true,},
        children: [
            { path: 'music',
              name: 'Works Music',
              component: Work_MusicView,
                meta: {
                    requireAuth: true,
                    worksTab: 'music'
                },
            },
            { path: 'drama',
              name: 'Works Drama',
              component: Work_DramaView,
                meta: {
                    requireAuth: true,
                    worksTab: 'drama'
                },
            }
        ]
    },
    {
        path: '/campaign',
        name: 'Campaign',
        component: Campaign_Layout,
        redirect: { name: 'Campaign Posts' },
        meta: { requireAuth: true},
        children: [
            {
                path: 'posts',
                alias: 'proposals',
                name: 'Campaign Posts',
                component: Campaign_PostsView,
                meta: {
                    requireAuth: true,
                    campaignTab: 'propose'
                }
            },
            {
                path: 'posts/create',
                alias: 'proposals/new',
                name: 'Campaign Create Posts',
                component: Campaign_CreatePostView,
                meta: {
                    requireAuth: true,
                    campaignTab: 'propose'
                }
            },
            {
                path: 'analytics',
                name: 'Campaign Performance',
                component: Campaign_AnalyticsView,
                meta: {
                    requireAuth: true,
                    campaignTab: 'online'
                }
            },
            {
                path: 'offline',
                name: 'Campaign Offline Performance',
                component: Campaign_OfflineListView,
                meta: {
                    requireAuth: true,
                    campaignTab: 'offline'
                },
            },
            {
                path: 'offline/:eventId',
                name: 'Campaign Offline Event Detail',
                component: Campaign_OfflineDetailView,
                meta: {
                    requireAuth: true,
                    campaignTab: 'offline'
                },
            },
        ]
    },
    {
        path: '/trending-artists',
        name: 'Trending Artists',
        component: TrendingArtistsView,
        meta: { requireAuth: true}
    },
    {
        path: '/artist/:artistId/:artistName',
        name: 'Artist',
        component: ArtistView,
        meta: { requireAuth: true}
    },
    {
        path: '/admin',
        name: 'Admin Portal',
        component: Admin_Layout,
        meta: {
            requireAuth: true,
            requireAdmin: true
        },
        children: [
            { path: 'campaigns',
              name: 'Manage Campaign',
              component: Admin_CampaignLayout,
              meta: {
                requireAuth: true,
                requireAdmin: true
            },
            children: [
                { path: '',
                  redirect: { name: 'Online Campaigns' }
                },
                { path: 'online',
                  name: 'Online Campaigns',
                  component: Admin_CampaignView,
                  meta: {
                      requireAuth: true,
                      requireAdmin: true
                  }
                },
                { path: 'offline',
                  name: 'Offline Event',
                  component:  Admin_OfflineEventView,
                  meta: {
                      requireAuth: true,
                      requireAdmin: true
                  }
                },
            ]},
            {  path: '/admin/events/:id',
               name: 'Admin Event Detail',
               component: Admin_EventDetailView,
               meta: {
                    requireAuth: true,
                    requireAdmin: true
               }
            },
            { path: 'users', name: 'Manage Users', component: Admin_UserView, meta: { requireAuth: true, requireAdmin: true }},
            { path: 'tenants', name: 'Manage Tenants', component: Admin_TenantView, meta: { requireAuth: true, requireAdmin: true }},
            { path: 'artists', name: 'Manage Artists', component: Admin_ArtistView, meta: { requireAuth: true, requireAdmin: true }},
            { path: 'dramas', name: 'Manage Dramas', component: Admin_DramaView, meta: { requireAuth: true, requireAdmin: true }},
        ]
    },
    // {
    //     path: '/payment/success',
    //     name: 'Payment Success',
    //     component: Payment_SuccessView,
    //     meta: { requireAuth: true}
    // }
]

  const router = createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes
  })


const getCurrentUser = () => {
  return new Promise((resolve, reject) => {
    const auth = getAuth()
    const removeListener = onAuthStateChanged(
      auth,
      (user) => {
        removeListener();
        resolve(user)
      },
      reject
    )
  })
}

// router.beforeEach(async (to, from, next) => {
//   if (to.matched.some((record) => record.meta.requireAuth)) {
//     if (await getCurrentUser()) {
//       next();
//     } else {
//       // alert("you dont have access!")
//       next("/auth/login")
//     }
//   } else {
//     if (await getCurrentUser()) {
//       next("/dashboard")
//       // next()
//     } else {
//       next()
//     }
//   }
// })

router.beforeEach(async (to, from, next) => {
    // public pages (e.g. artist share links) skip login and profile checks entirely
    if (to.meta.public) {
        return next()
    }

    const auth = getAuth()
    // console.log(">>> [Router Guard] navigating to:", to.path, "from:", from.path)

    // wait Firebase to initialize
    const user = await new Promise(resolve => {
        const unsubscribe = onAuthStateChanged(auth, u => {
            unsubscribe()
            resolve(u)
        })
    })

    // if not login
    if (!user) {
        if (to.path === '/auth/login' || to.path === '/auth/register') {
            // console.log("[Router Guard] not logged in, allow:", to.path)
            return next()
        }
        // forced to return to /login
        // console.log("[Router Guard] not logged in, redirect to /auth/login")
        return next('/auth/login')
    }

    // if login, check profile
    let profile = null

    try {
        profile = await currentProfile()
        // console.log("[Router Guard] profile result:", profile)
    } catch (err) {
        console.error("[Router Guard] currentProfile error:", err)
        return next('/auth/login') // fallback 避免卡死
    }


    // const profile = await currentProfile()
    if (!profile && to.path !== '/auth/register/details') {
         // console.log("[Router Guard] no profile, redirect to /auth/register/details")
        return next('/auth/register/details')
    }


    // already login, and profile exists
    // console.log("[Router Guard] all checks passed, proceed to:", to.path)
    next()
})

export default router
