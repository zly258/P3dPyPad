using System;
using System.Globalization;
using System.IO;
using System.Net;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;

using AcadApp = Autodesk.AutoCAD.ApplicationServices.Application;

namespace P3dPyPad
{
    /// <summary>
    /// 启动后台检查 GitHub 最新 Release 版本。
    /// 全程在后台线程发起轻量 HTTP 请求，不阻塞 AutoCAD 启动；网络不可用或超时静默跳过；
    /// 仅当远端正式版高于当前插件版本且未被用户跳过时，在 AutoCAD 空闲时弹窗提示。
    /// </summary>
    public static class GitHubUpdateService
    {
        public const string LatestReleaseApiUrl = "https://api.github.com/repos/zly258/P3dPyPad/releases/latest";
        public const string ReleasesPageUrl = "https://github.com/zly258/P3dPyPad/releases/latest";
        public const string SkippedVersionSettingKey = "Update.SkippedVersion";

        private static int _started;
        private static readonly object PendingSync = new object();
        private static ReleaseUpdateInfo _pendingInfo;
        private static bool _idleHooked;

        public sealed class ReleaseUpdateInfo
        {
            public string CurrentVersion { get; set; }
            public string LatestTag { get; set; }
            public string Title { get; set; }
            public string ReleaseNotesHtml { get; set; }
            public string HtmlUrl { get; set; }
        }

        /// <summary>插件初始化时调用：在后台线程异步检查 GitHub Release 更新。</summary>
        public static void StartBackgroundCheckOnLoad()
        {
#if APPSTORE_BUILD
            // Autodesk App Store 版本：更新由商店统一分发，不启动外部更新检查与赞助提示。
            return;
#else
            if (Interlocked.Exchange(ref _started, 1) != 0) return;

            // 统一启动提示：GitHub Release 更新检查 + 每周赞助提示（同一窗口）
            try
            {
                string current = GetCurrentVersionString();
                StartupNotice.Config = new NoticeConfig
                {
                    AppName = "P3dPyPad",
                    ProductSlug = "P3dPyPad",
                    Repo = "zly258/P3dPyPad",
                    Subtitle = "AutoCAD Plant 3D 参数化构件工作台",
                    Description = "AI Skills 驱动的 AutoCAD Plant 3D 参数化建库工具集：集成免重启热更新、独立 Python 三维外形复刻、WebAssembly 预览、一键部署回滚与槽式电缆桥架转换，内置 639 个开源构件脚本。",
                    CurrentVersion = current,
                    GiteeUrl = "https://gitee.com/zhangly258/P3dPyPad",
                    LicenseName = "GPL-3.0 License",
                };
                StartupNotice.InvokeOnUi = delegate(Action action)
                {
                    EventHandler handler = null;
                    handler = delegate(object s, EventArgs e)
                    {
                        try { AcadApp.Idle -= handler; } catch { }
                        try { action(); } catch { }
                    };
                    AcadApp.Idle += handler;
                };
                StartupNotice.ScheduleStartupCheck(delegate(Window win)
                {
                    UserSettings.ShowModelessWindowOnAutoCad(win);
                });
            }
            catch
            {
                // 异常时静默忽略，绝不影响插件正常使用
            }
#endif
        }

        /// <summary>插件卸载时清理可能挂起的空闲通知事件。</summary>
        public static void CancelPendingNotification()
        {
            lock (PendingSync)
            {
                _pendingInfo = null;
                if (_idleHooked)
                {
                    try { AcadApp.Idle -= OnApplicationIdleShowUpdate; } catch { }
                    _idleHooked = false;
                }
            }
        }

        /// <summary>标记某版本为“跳过此版本”，后续启动不再重复弹窗。</summary>
        public static void SkipVersion(string tag)
        {
            if (string.IsNullOrWhiteSpace(tag)) return;
            UserSettings.Set(SkippedVersionSettingKey, tag.Trim());
        }

        /// <summary>获取当前程序集版本号（形如 1.2.0）。</summary>
        public static string GetCurrentVersionString()
        {
            Assembly asm = typeof(GitHubUpdateService).Assembly;
            string raw =
                asm.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion
                ?? asm.GetName().Version?.ToString()
                ?? "1.0.0";
            int plusIdx = raw.IndexOf('+');
            if (plusIdx > 0) raw = raw.Substring(0, plusIdx);
            return raw.Trim();
        }

        private static ReleaseUpdateInfo FetchNewerReleaseIfAny()
        {
            string currentStr = GetCurrentVersionString();
            if (!TryParseSemVer(currentStr, out Version currentVer)) return null;

            string json = DownloadLatestReleaseJson(currentStr);
            if (string.IsNullOrWhiteSpace(json)) return null;

            if (TryExtractJsonBool(json, "draft", out bool isDraft) && isDraft) return null;
            if (TryExtractJsonBool(json, "prerelease", out bool isPre) && isPre) return null;

            string tagName = ExtractJsonString(json, "tag_name");
            if (string.IsNullOrWhiteSpace(tagName)) return null;
            if (!TryParseSemVer(tagName, out Version remoteVer)) return null;

            if (remoteVer <= currentVer) return null;

            string skipped = UserSettings.Get(SkippedVersionSettingKey, string.Empty);
            if (!string.IsNullOrWhiteSpace(skipped) &&
                string.Equals(skipped.Trim(), tagName.Trim(), StringComparison.OrdinalIgnoreCase))
            {
                return null;
            }

            string title = ExtractJsonString(json, "name");
            string htmlUrl = ExtractJsonString(json, "html_url");
            string bodyHtml = ExtractJsonString(json, "body_html");

            return new ReleaseUpdateInfo
            {
                CurrentVersion = currentStr,
                LatestTag = tagName.Trim(),
                Title = string.IsNullOrWhiteSpace(title) ? tagName.Trim() : title.Trim(),
                ReleaseNotesHtml = BuildReleaseNotesDocumentHtml(ExtractPreferredReleaseNotesHtml(bodyHtml)),
                HtmlUrl = string.IsNullOrWhiteSpace(htmlUrl) ? ReleasesPageUrl : htmlUrl.Trim()
            };
        }

        private static string DownloadLatestReleaseJson(string currentVersion)
        {
#if NET8_0_OR_GREATER
            using (var handler = new System.Net.Http.HttpClientHandler
            {
                AutomaticDecompression = DecompressionMethods.GZip | DecompressionMethods.Deflate
            })
            using (var client = new System.Net.Http.HttpClient(handler)
            {
                Timeout = TimeSpan.FromSeconds(8)
            })
            {
                client.DefaultRequestHeaders.UserAgent.ParseAdd("P3dPyPad/" + currentVersion);
                client.DefaultRequestHeaders.Accept.ParseAdd("application/vnd.github.html+json");
                using (var resp = client.GetAsync(LatestReleaseApiUrl).GetAwaiter().GetResult())
                {
                    if (!resp.IsSuccessStatusCode) return null;
                    return resp.Content.ReadAsStringAsync().GetAwaiter().GetResult();
                }
            }
#else
            try
            {
                // .NET Framework 4.8 默认可能未启用 TLS 1.2，访问 GitHub API 必须开启
                ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
            }
            catch { }

            HttpWebRequest req = (HttpWebRequest)WebRequest.Create(LatestReleaseApiUrl);
            req.Method = "GET";
            req.UserAgent = "P3dPyPad/" + currentVersion;
            req.Accept = "application/vnd.github.html+json";
            req.Timeout = 8000;
            req.ReadWriteTimeout = 8000;
            req.AutomaticDecompression = DecompressionMethods.GZip | DecompressionMethods.Deflate;

            using (HttpWebResponse resp = (HttpWebResponse)req.GetResponse())
            {
                if (resp.StatusCode != HttpStatusCode.OK) return null;
                using (Stream stream = resp.GetResponseStream())
                {
                    if (stream == null) return null;
                    using (var reader = new StreamReader(stream, Encoding.UTF8))
                    {
                        return reader.ReadToEnd();
                    }
                }
            }
#endif
        }

        private static void ScheduleNotificationOnAutoCadIdle(ReleaseUpdateInfo info)
        {
            lock (PendingSync)
            {
                _pendingInfo = info;
                if (!_idleHooked)
                {
                    AcadApp.Idle += OnApplicationIdleShowUpdate;
                    _idleHooked = true;
                }
            }
        }

        private static void OnApplicationIdleShowUpdate(object sender, EventArgs e)
        {
            ReleaseUpdateInfo info;
            lock (PendingSync)
            {
                if (_idleHooked)
                {
                    try { AcadApp.Idle -= OnApplicationIdleShowUpdate; } catch { }
                    _idleHooked = false;
                }
                info = _pendingInfo;
                _pendingInfo = null;
            }

            if (info == null) return;

            try
            {
                var win = new UpdateAvailableWindow(info);
                UserSettings.ShowModelessWindowOnAutoCad(win);
            }
            catch
            {
                // 弹窗异常时忽略，不影响主程序运行
            }
        }

        /// <summary>解析形如 v1.2.0 / 1.2.0 / 1.2.0.0 的语义化版本号。</summary>
        internal static bool TryParseSemVer(string text, out Version version)
        {
            version = null;
            if (string.IsNullOrWhiteSpace(text)) return false;

            string s = text.Trim();
            if (s.StartsWith("v", StringComparison.OrdinalIgnoreCase))
                s = s.Substring(1);

            int sepIdx = s.IndexOfAny(new[] { '-', '+' });
            if (sepIdx > 0) s = s.Substring(0, sepIdx);

            string[] parts = s.Split('.');
            if (parts.Length < 2 || parts.Length > 4) return false;

            int[] nums = new int[4];
            for (int i = 0; i < parts.Length; i++)
            {
                if (!int.TryParse(parts[i], NumberStyles.Integer, CultureInfo.InvariantCulture, out int n) || n < 0)
                    return false;
                nums[i] = n;
            }

            version = new Version(nums[0], nums[1], nums[2], nums[3]);
            return true;
        }

        /// <summary>优先提取 GitHub 渲染后的双语 Release HTML 中的简体中文部分。</summary>
        internal static string ExtractPreferredReleaseNotesHtml(string bodyHtml)
        {
            const string fallback = "<p>请点击下方「前往下载」查看本次更新的完整说明与安装包。</p>";
            if (string.IsNullOrWhiteSpace(bodyHtml))
                return fallback;

            string normalized = bodyHtml.Replace("\r\n", "\n").Trim();

            // 按 <hr> 分隔语言段，兼容 P3dPyPad 双语模板（v1.6.x–v1.7.x，含顶部热修复段）以及 <h2>简体中文</h2> 模板
            string[] rawSections = System.Text.RegularExpressions.Regex.Split(
                normalized,
                @"<hr\b[^>]*/?>",
                System.Text.RegularExpressions.RegexOptions.IgnoreCase);

            var keptSections = new System.Collections.Generic.List<string>(rawSections.Length);
            bool hasChineseSection = false;

            for (int i = 0; i < rawSections.Length; i++)
            {
                string section = CleanReleaseNotesSectionHtml(rawSections[i]);
                if (string.IsNullOrWhiteSpace(section)) continue;

                bool isChineseHeading = System.Text.RegularExpressions.Regex.IsMatch(
                    section,
                    @"<h[1-6]\b[^>]*>[^<]*简体中文",
                    System.Text.RegularExpressions.RegexOptions.IgnoreCase);
                bool isEnglishHeading = System.Text.RegularExpressions.Regex.IsMatch(
                    section,
                    @"<h[1-6]\b[^>]*>[^<]*\bEnglish\b",
                    System.Text.RegularExpressions.RegexOptions.IgnoreCase);

                if (isEnglishHeading && !isChineseHeading)
                {
                    // 若前面已保留中文内容（如热修复段或简体中文主段），遇到英文段后直接截断
                    if (hasChineseSection || keptSections.Count > 0)
                        break;
                    keptSections.Add(section);
                    continue;
                }

                if (isChineseHeading)
                {
                    hasChineseSection = true;
                    // 跳过只用于语言分区的“简体中文”顶层标题，避免与弹窗标题栏重复
                    section = System.Text.RegularExpressions.Regex.Replace(
                        section,
                        @"^\s*<h[1-2]\b[^>]*>[^<]*简体中文[^<]*</h[1-2]>\s*",
                        string.Empty,
                        System.Text.RegularExpressions.RegexOptions.IgnoreCase).Trim();
                }

                if (!string.IsNullOrWhiteSpace(section))
                    keptSections.Add(section);
            }

            if (keptSections.Count == 0)
                return fallback;

            return string.Join("\n<hr />\n", keptSections);
        }

        /// <summary>移除语言切换导航栏与空锚点段落，保持弹窗正文干净。</summary>
        private static string CleanReleaseNotesSectionHtml(string sectionHtml)
        {
            if (string.IsNullOrWhiteSpace(sectionHtml)) return string.Empty;

            // 移除顶部中英文跳转导航（<p ...><a href="#...">简体中文</a> | <a href="#...">English</a></p>）
            string cleaned = System.Text.RegularExpressions.Regex.Replace(
                sectionHtml,
                @"<p\b[^>]*>(?:(?!</p>).)*href\s*=\s*""#(?:(?!</p>).)*简体中文(?:(?!</p>).)*English(?:(?!</p>).)*</p>",
                string.Empty,
                System.Text.RegularExpressions.RegexOptions.IgnoreCase | System.Text.RegularExpressions.RegexOptions.Singleline);

            // 移除 GitHub 自动生成的空锚点段落（<p><a id="user-content-..."></a></p>）
            cleaned = System.Text.RegularExpressions.Regex.Replace(
                cleaned,
                @"<p\b[^>]*>\s*<a\s+id\s*=\s*""[^""]*""\s*>\s*</a>\s*</p>",
                string.Empty,
                System.Text.RegularExpressions.RegexOptions.IgnoreCase);

            return cleaned.Trim();
        }

        /// <summary>将 GitHub body_html 片段包装为带本地统一样式的完整 HTML 文档（无外部脚本/样式依赖）。</summary>
        internal static string BuildReleaseNotesDocumentHtml(string bodyFragmentHtml)
        {
            string content = string.IsNullOrWhiteSpace(bodyFragmentHtml)
                ? "<p>请点击下方「前往下载」查看本次更新的完整说明与安装包。</p>"
                : bodyFragmentHtml;

            return "<!DOCTYPE html>\n"
                 + "<html lang=\"zh-CN\">\n"
                 + "<head>\n"
                 + "<meta http-equiv=\"X-UA-Compatible\" content=\"IE=edge\" />\n"
                 + "<meta http-equiv=\"Content-Type\" content=\"text/html; charset=utf-8\" />\n"
                 + "<style>\n"
                 + "html, body { margin: 0; padding: 0; background: #FFFFFF; color: #1F2933; "
                 + "font-family: \"Microsoft YaHei UI\", \"Microsoft YaHei\", \"Segoe UI\", \"Segoe UI Emoji\", sans-serif; "
                 + "font-size: 12.5px; line-height: 1.6; }\n"
                 + "body { padding: 10px 12px; overflow-y: auto; overflow-x: hidden; word-wrap: break-word; }\n"
                 + "h1, h2, h3, h4 { margin: 12px 0 6px; font-weight: 600; line-height: 1.35; }\n"
                 + "h1:first-child, h2:first-child, h3:first-child, p:first-child, blockquote:first-child { margin-top: 0; }\n"
                 + "h1 { font-size: 15px; color: #1F2933; padding-bottom: 4px; border-bottom: 1px solid #E2E8F0; }\n"
                 + "h2 { font-size: 14px; color: #1F2933; padding-bottom: 4px; border-bottom: 1px solid #E2E8F0; }\n"
                 + "h3 { font-size: 13px; color: #285F88; }\n"
                 + "h4 { font-size: 12.5px; color: #334155; }\n"
                 + "p { margin: 6px 0; }\n"
                 + "ul, ol { margin: 4px 0 8px; padding-left: 20px; }\n"
                 + "li { margin: 3px 0; }\n"
                 + "a { color: #2F6F9F; text-decoration: none; }\n"
                 + "a:hover { text-decoration: underline; }\n"
                 + "code, tt { font-family: Consolas, \"Courier New\", monospace; font-size: 11.5px; "
                 + "background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 2px; padding: 0 3px; }\n"
                 + "pre { margin: 6px 0 8px; padding: 8px 10px; background: #F8FAFC; "
                 + "border: 1px solid #E2E8F0; border-radius: 2px; overflow-x: auto; "
                 + "font-family: Consolas, \"Courier New\", monospace; font-size: 11px; line-height: 1.5; "
                 + "white-space: pre; word-wrap: normal; word-break: normal; }\n"
                 + "pre code { background: transparent; border: none; padding: 0; font-size: 11px; "
                 + "white-space: pre; word-wrap: normal; word-break: normal; }\n"
                 + "a tt { background: transparent; border: none; padding: 0; }\n"
                 + "table { width: 100%; border-collapse: collapse; margin: 6px 0 8px; font-size: 11.5px; }\n"
                 + "th, td { border: 1px solid #E2E8F0; padding: 5px 7px; text-align: left; vertical-align: top; }\n"
                 + "th { background: #F8FAFC; color: #334155; font-weight: 600; white-space: nowrap; }\n"
                 + "blockquote { margin: 6px 0 8px; padding: 6px 10px; border-left: 3px solid #2F6F9F; "
                 + "background: #F8FAFC; color: #475569; }\n"
                 + "blockquote p { margin: 0; }\n"
                 + "hr { border: none; border-top: 1px solid #E2E8F0; margin: 10px 0; }\n"
                 + "img { max-width: 100%; height: auto; }\n"
                 + "</style>\n"
                 + "</head>\n"
                 + "<body>\n"
                 + content + "\n"
                 + "</body>\n"
                 + "</html>";
        }

        // ---------- 极简顶层 JSON 字段提取（不引入外部 JSON 依赖，兼容 net48 与 net8，避免命中嵌套对象同名字段） ----------

        private static bool TryFindTopLevelJsonValueStart(string json, string fieldName, out int valueStart)
        {
            valueStart = -1;
            if (string.IsNullOrEmpty(json) || string.IsNullOrEmpty(fieldName)) return false;

            int i = 0;
            int depth = 0;
            while (i < json.Length)
            {
                char ch = json[i];
                if (ch == '{' || ch == '[')
                {
                    depth++;
                    i++;
                    continue;
                }
                if (ch == '}' || ch == ']')
                {
                    depth--;
                    i++;
                    continue;
                }
                if (ch == '"')
                {
                    string keyOrVal = ReadJsonStringLiteral(json, ref i);
                    if (depth == 1)
                    {
                        int j = i;
                        while (j < json.Length && char.IsWhiteSpace(json[j])) j++;
                        if (j < json.Length && json[j] == ':')
                        {
                            j++;
                            while (j < json.Length && char.IsWhiteSpace(json[j])) j++;
                            if (string.Equals(keyOrVal, fieldName, StringComparison.Ordinal))
                            {
                                valueStart = j;
                                return true;
                            }
                            i = j;
                            continue;
                        }
                    }
                    continue;
                }
                i++;
            }
            return false;
        }

        private static string ExtractJsonString(string json, string fieldName)
        {
            if (!TryFindTopLevelJsonValueStart(json, fieldName, out int i)) return null;
            if (i < json.Length && json[i] == '"')
                return ReadJsonStringLiteral(json, ref i);
            return null;
        }

        private static bool TryExtractJsonBool(string json, string fieldName, out bool value)
        {
            value = false;
            if (!TryFindTopLevelJsonValueStart(json, fieldName, out int i)) return false;

            if (i + 4 <= json.Length && string.Compare(json, i, "true", 0, 4, StringComparison.Ordinal) == 0)
            {
                value = true;
                return true;
            }
            if (i + 5 <= json.Length && string.Compare(json, i, "false", 0, 5, StringComparison.Ordinal) == 0)
            {
                value = false;
                return true;
            }
            return false;
        }

        private static string ReadJsonStringLiteral(string s, ref int i)
        {
            var sb = new StringBuilder();
            if (i >= s.Length || s[i] != '"') return string.Empty;
            i++;
            while (i < s.Length)
            {
                char ch = s[i];
                if (ch == '"') { i++; break; }
                if (ch == '\\' && i + 1 < s.Length)
                {
                    i++;
                    char esc = s[i];
                    switch (esc)
                    {
                        case 'n': sb.Append('\n'); break;
                        case 'r': sb.Append('\r'); break;
                        case 't': sb.Append('\t'); break;
                        case 'b': sb.Append('\b'); break;
                        case 'f': sb.Append('\f'); break;
                        case 'u':
                            if (i + 4 < s.Length &&
                                int.TryParse(s.Substring(i + 1, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture, out int code))
                            {
                                sb.Append((char)code);
                                i += 4;
                            }
                            break;
                        default: sb.Append(esc); break;
                    }
                    i++;
                    continue;
                }
                sb.Append(ch);
                i++;
            }
            return sb.ToString();
        }
    }
}
