package io.kplayer.android.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.TimeUnit

object NetworkRepository {
    private val client = OkHttpClient.Builder()
        .connectTimeout(12, TimeUnit.SECONDS)
        .readTimeout(18, TimeUnit.SECONDS)
        .followRedirects(true)
        .build()

    private const val UA = "KPlayer-Android/2.0.4"
    private val REPO_SLUG_REGEX = Regex("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    private val DIRECT_MEDIA_EXT_REGEX = Regex("\\.(m3u8|mp4|mkv|avi|mov|ts|webm|flv|mp3|aac|flac|ogg)(\\?|#|$)", RegexOption.IGNORE_CASE)

    private val RADIO_MIRRORS = listOf(
        "https://de1.api.radio-browser.info",
        "https://nl1.api.radio-browser.info",
        "https://at1.api.radio-browser.info",
    )

    private fun fetchText(url: String, referer: String? = null): String? {
        val builder = Request.Builder()
            .url(url)
            .header("User-Agent", UA)
        if (!referer.isNullOrBlank()) {
            builder.header("Referer", referer)
        }
        return runCatching {
            client.newCall(builder.build()).execute().use { resp ->
                if (!resp.isSuccessful) return null
                resp.body?.string()
            }
        }.getOrNull()
    }

    // ==================== ONLINE RADIO (Radio-Browser Open Directory) ====================

    suspend fun fetchRadioStations(category: String): List<RadioStation> = withContext(Dispatchers.IO) {
        val path = when (category) {
            "Brasil" -> "/json/stations/bycountrycodeexact/BR?limit=60&order=clickcount&reverse=true&hidebroken=true"
            "Mais ouvidas" -> "/json/stations/topclick/60?hidebroken=true"
            "Pop" -> "/json/stations/bytag/pop?limit=60&order=clickcount&reverse=true&hidebroken=true"
            "Rock" -> "/json/stations/bytag/rock?limit=60&order=clickcount&reverse=true&hidebroken=true"
            "Notícias" -> "/json/stations/bytag/news?limit=60&order=clickcount&reverse=true&hidebroken=true"
            else -> "/json/stations/bycountrycodeexact/BR?limit=60&order=clickcount&reverse=true&hidebroken=true"
        }

        for (mirror in RADIO_MIRRORS) {
            val body = fetchText("$mirror$path") ?: continue
            val arr = runCatching { JSONArray(body) }.getOrNull() ?: continue
            val stations = mutableListOf<RadioStation>()
            for (i in 0 until arr.length()) {
                val o = arr.optJSONObject(i) ?: continue
                val streamUrl = o.optString("url_resolved").ifBlank { o.optString("url") }.trim()
                if (!streamUrl.startsWith("http://") && !streamUrl.startsWith("https://")) continue
                stations.add(
                    RadioStation(
                        id = o.optString("stationuuid").ifBlank { "radio-$i" },
                        name = o.optString("name").trim().ifBlank { "Rádio ${i + 1}" },
                        url = streamUrl,
                        country = o.optString("country").ifBlank { "Internacional" },
                        tags = o.optString("tags"),
                        codec = o.optString("codec").ifBlank { "STREAM" },
                        bitrate = o.optInt("bitrate", 128),
                        favicon = o.optString("favicon"),
                    ),
                )
            }
            if (stations.isNotEmpty()) return@withContext stations
        }
        emptyList()
    }

    // ==================== USER IPTV LINKS ONLY ====================

    // ==================== AUTO-UPDATE CHECKER (GitHub updates/ folder) ====================

    private fun compareSemver(a: String, b: String): Int {
        val pa = a.trim().removePrefix("v").removePrefix("V").split(".").map { it.toIntOrNull() ?: 0 }
        val pb = b.trim().removePrefix("v").removePrefix("V").split(".").map { it.toIntOrNull() ?: 0 }
        for (i in 0 until 3) {
            val diff = (pa.getOrElse(i) { 0 }) - (pb.getOrElse(i) { 0 })
            if (diff != 0) return diff
        }
        return 0
    }

    suspend fun checkAppUpdate(
        repoSlug: String,
        currentVersion: String = "2.0.4",
        branch: String = "main",
    ): AppUpdateInfo? = withContext(Dispatchers.IO) {
        val cleanRepo = repoSlug.trim()
        if (!REPO_SLUG_REGEX.matches(cleanRepo)) return@withContext null
        val cleanBranch = branch.trim().ifBlank { "main" }.replace(Regex("[^A-Za-z0-9._/-]"), "")
        val manifestUrl = "https://raw.githubusercontent.com/$cleanRepo/$cleanBranch/updates/latest.json"
        val raw = fetchText(manifestUrl) ?: return@withContext null
        val obj = runCatching { JSONObject(raw) }.getOrNull() ?: return@withContext null
        val latest = obj.optString("version").trim().ifBlank { return@withContext null }
        val androidObj = obj.optJSONObject("android")
        val apkPath = androidObj?.optString("path").orEmpty().trimStart('/')
        val apkUrl = androidObj?.optString("downloadUrl").orEmpty().ifBlank {
            if (apkPath.isNotBlank()) "https://raw.githubusercontent.com/$cleanRepo/$cleanBranch/$apkPath" else ""
        }
        val notesArr = obj.optJSONArray("notes")
        val notes = buildList {
            if (notesArr != null) {
                for (i in 0 until notesArr.length()) {
                    val line = notesArr.optString(i).trim()
                    if (line.isNotBlank()) add(line)
                }
            }
        }
        AppUpdateInfo(
            currentVersion = currentVersion,
            latestVersion = latest,
            updateAvailable = compareSemver(latest, currentVersion) > 0,
            apkUrl = apkUrl,
            sha256 = androidObj?.optString("sha256").orEmpty(),
            notes = notes,
        )
    }

    suspend fun fetchIptvCategories(
        userPlaylists: Map<String, List<IptvChannel>>,
    ): List<IptvCategory> = withContext(Dispatchers.IO) {
        userPlaylists.map { (name, items) ->
            IptvCategory("user:$name", name, items.size)
        }
    }

    suspend fun fetchIptvItems(
        categoryId: String,
        userPlaylists: Map<String, List<IptvChannel>>,
    ): List<IptvChannel> = withContext(Dispatchers.IO) {
        val key = categoryId.removePrefix("user:")
        userPlaylists[key].orEmpty()
    }

    suspend fun fetchUserPlaylistFromUrl(url: String): List<IptvChannel> = withContext(Dispatchers.IO) {
        val cleanUrl = url.trim()
        if (!cleanUrl.startsWith("http://") && !cleanUrl.startsWith("https://")) return@withContext emptyList()
        if (DIRECT_MEDIA_EXT_REGEX.containsMatchIn(cleanUrl)) {
            if (!cleanUrl.contains(".m3u8", ignoreCase = true)) {
                val label = cleanUrl.substringAfterLast('/').substringBefore('?').ifBlank { "Stream Direto" }
                return@withContext listOf(
                    IptvChannel(
                        id = "user-direct-${cleanUrl.hashCode()}",
                        name = label,
                        url = cleanUrl,
                        group = "Meus Links",
                        mediaType = "live",
                    ),
                )
            }
        }
        val raw = fetchText(cleanUrl)
        if (!raw.isNullOrBlank()) {
            val looksHlsPlaylist = raw.contains("#EXT-X-STREAM-INF", ignoreCase = true) ||
                raw.contains("#EXT-X-TARGETDURATION", ignoreCase = true) ||
                raw.contains("#EXT-X-MEDIA-SEQUENCE", ignoreCase = true)
            if (!looksHlsPlaylist) {
                val parsed = MediaScanner.parseM3uPlaylist(raw, "Meus Links")
                if (parsed.isNotEmpty()) return@withContext parsed
            }
        }
        val fallbackLabel = cleanUrl.substringAfterLast('/').substringBefore('?').ifBlank { "Link IPTV" }
        listOf(
            IptvChannel(
                id = "user-link-${cleanUrl.hashCode()}",
                name = fallbackLabel,
                url = cleanUrl,
                group = "Meus Links",
                mediaType = "live",
            ),
        )
    }

    // ==================== PLACAR DA BOLA (LIVE FOOTBALL SCORES) ====================

    suspend fun fetchFootballMatches(): List<FootballMatch> = withContext(Dispatchers.IO) {
        val leagues = listOf(
            Triple("bra.1", "Brasileirão Série A", "br"),
            Triple("conmebol.libertadores", "Libertadores", "br"),
            Triple("uefa.champions", "Champions League", "eu"),
            Triple("eng.1", "Premier League", "eu"),
            Triple("esp.1", "La Liga", "eu"),
        )
        val out = mutableListOf<FootballMatch>()
        for ((slug, leagueName, region) in leagues) {
            val raw = fetchText("https://site.api.espn.com/apis/site/v2/sports/soccer/$slug/scoreboard")
                ?: continue
            val root = runCatching { JSONObject(raw) }.getOrNull() ?: continue
            val events = root.optJSONArray("events") ?: continue
            for (i in 0 until events.length()) {
                val ev = events.optJSONObject(i) ?: continue
                val comp = ev.optJSONArray("competitions")?.optJSONObject(0) ?: continue
                val competitors = comp.optJSONArray("competitors") ?: continue
                if (competitors.length() < 2) continue
                val homeObj = (0 until competitors.length()).mapNotNull { competitors.optJSONObject(it) }
                    .firstOrNull { it.optString("homeAway") == "home" } ?: competitors.optJSONObject(0)
                val awayObj = (0 until competitors.length()).mapNotNull { competitors.optJSONObject(it) }
                    .firstOrNull { it.optString("homeAway") == "away" } ?: competitors.optJSONObject(1)
                val statusObj = comp.optJSONObject("status")
                val typeObj = statusObj?.optJSONObject("type")
                val stateRaw = typeObj?.optString("state") ?: "pre"
                val state = when (stateRaw) {
                    "in" -> "live"
                    "post" -> "post"
                    else -> "pre"
                }
                val detail = typeObj?.optString("shortDetail").orEmpty()
                out.add(
                    FootballMatch(
                        id = "$slug:${ev.optString("id")}",
                        league = leagueName,
                        region = region,
                        home = homeObj.optJSONObject("team")?.optString("shortDisplayName") ?: "Casa",
                        away = awayObj.optJSONObject("team")?.optString("shortDisplayName") ?: "Visitante",
                        homeScore = if (state == "pre") "-" else homeObj.optString("score", "0"),
                        awayScore = if (state == "pre") "-" else awayObj.optString("score", "0"),
                        status = detail.ifBlank { if (state == "live") "AO VIVO" else "Agendado" },
                        state = state,
                        timeLabel = statusObj?.optString("displayClock").orEmpty(),
                    ),
                )
            }
        }
        out.sortedBy {
            when (it.state) {
                "live" -> 0
                "pre" -> 1
                else -> 2
            }
        }
    }
}
