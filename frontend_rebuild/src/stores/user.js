import { defineStore } from "pinia";
import { getAuth } from "firebase/auth"
import { normalizeFollowedArtists } from "@/libs/followedArtists.js"

// store user token in pinia
export const useUserStore = defineStore("user", {
  state: () => ({
    firebase_id: null,
    email: null,
    name: null,
    photo: null,
    tenant: null,
    firebaseToken: null,
    followedArtists: [],
    admin: null,
    created_at: null,
    last_login_at: null,
    isPremium: null,
    plan: null,
    expiredAt: null,
    billingInterval: null,
  }),
  getters: {
    hasActivePremium: (state) => {
      if (!state.isPremium) return false
      if (!state.expiredAt) return true

      const raw = String(state.expiredAt).trim()
      const isDateOnly = /^\d{4}-\d{2}-\d{2}$/.test(raw)
      const expiredAt = new Date(isDateOnly ? `${raw}T23:59:59.999` : raw)

      if (Number.isNaN(expiredAt.getTime())) return !!state.isPremium
      return Date.now() <= expiredAt.getTime()
    },
  },
  actions: {
    // get user state in the backend
    async fetchMe() {
      const userStore = useUserStore()
      const auth = getAuth()
      const user = auth.currentUser

      if (!user) {
        // console.log("[userStore] fetchMe skipped: no user logged in")
        return
      }
      // refresh token
      const idToken = await user.getIdToken(true)

      try {
      const res = await fetch("/api/user/me", {
        headers: {
          Authorization: `Bearer ${idToken}`
        }
      })

        if (!res.ok) {
          throw new Error(`fetchMe failed: ${res.status}`)
        }

        const user = await res.json()
        // console.log("print user: ", user)
        this.setUser(user)
        this.setFollowedArtists(user.followed_artists)
      } catch (err) {
        console.error("[userStore] fetchMe error:", err)
      }
    },
    // update user state
    setUser(user) {
      this.firebase_id = user.firebase_id;
      this.email = user.email;
      this.name = user.name;
      this.photo = user.photo;
      this.tenant = user.tenant;
      if (Array.isArray(user.followedArtists)) {
        this.setFollowedArtists(user.followedArtists);
      }
      this.admin = user.admin;
      this.created_at = user.created_at;
      this.last_login_at = user.last_login_at;
      this.isPremium = !!user.is_premium;
      this.plan = user.plan;

      // Accept either backend field name to avoid UI breakage.
      this.expiredAt = user.premium_expired_at ?? user.expired_at ?? null;
    },
    reset() {
      this.firebase_id = null
      this.email = null
      this.name = null
      this.photo = null
      this.tenant = null
      this.followedArtists = []
      this.admin = null
      this.created_at = null
      this.last_login_at = null
      this.isPremium = false
      this.plan = null
      this.expiredAt = null
    },
    setFollowedArtists(artists) {
      // console.log("Setting followedArtists in store:", artists);
      this.followedArtists = normalizeFollowedArtists(artists);
    },
    removeFollowedArtist(artistId) {
      this.followedArtists = this.followedArtists.filter(
          a => a.artist_id !== artistId
      );
    },
  },
  persist: {
    // repair lists saved in the browser before every entry had an `id`
    afterHydrate: ({ store }) => store.setFollowedArtists(store.followedArtists),
  },
});
