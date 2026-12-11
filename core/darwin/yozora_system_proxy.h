#ifndef YOZORA_SYSTEM_PROXY_H
#define YOZORA_SYSTEM_PROXY_H

#include <CoreFoundation/CFNumber.h>
#include <CFNetwork/CFProxySupport.h>
#include <curl/curl.h>
#include <stdio.h>
#include <string.h>

static inline void yozora_apply_system_proxy(CURL *handle, const char *address)
{
    int secure = !strncmp(address, "https://", 8);
    if (!secure && strncmp(address, "http://", 7))
        return;
    CFDictionaryRef settings = CFNetworkCopySystemProxySettings();
    if (!settings)
        return;
    CFURLRef url = CFURLCreateWithBytes(kCFAllocatorDefault, (const UInt8 *)address,
        strlen(address), kCFStringEncodingUTF8, NULL);
    // The iOS Wi-Fi settings supply one HTTP proxy for both schemes.
    CFNumberRef manual = (CFNumberRef)CFDictionaryGetValue(settings, kCFNetworkProxiesHTTPEnable);
    int manual_enabled = 0;
    if (secure && url && manual && CFNumberGetValue(manual, kCFNumberIntType, &manual_enabled) && manual_enabled) {
        CFMutableStringRef lookup = CFStringCreateMutableCopy(kCFAllocatorDefault, 0, CFURLGetString(url));
        if (lookup) {
            CFStringDelete(lookup, CFRangeMake(4, 1));
            CFURLRef http_url = CFURLCreateWithString(kCFAllocatorDefault, lookup, NULL);
            CFRelease(lookup);
            if (http_url) {
                CFRelease(url);
                url = http_url;
            }
        }
    }
    CFArrayRef proxies = url ? CFNetworkCopyProxiesForURL(url, settings) : NULL;
    if (url)
        CFRelease(url);
    CFRelease(settings);
    if (!proxies)
        return;

    if (CFArrayGetCount(proxies)) {
        CFDictionaryRef proxy = (CFDictionaryRef)CFArrayGetValueAtIndex(proxies, 0);
        CFStringRef type = (CFStringRef)CFDictionaryGetValue(proxy, kCFProxyTypeKey);
        if (type && CFEqual(type, kCFProxyTypeNone)) {
            curl_easy_setopt(handle, CURLOPT_PROXY, "");
        } else if (type && (CFEqual(type, kCFProxyTypeHTTP) || CFEqual(type, kCFProxyTypeHTTPS))) {
            CFStringRef host = (CFStringRef)CFDictionaryGetValue(proxy, kCFProxyHostNameKey);
            CFNumberRef port = (CFNumberRef)CFDictionaryGetValue(proxy, kCFProxyPortNumberKey);
            char name[256];
            int number = 0;
            if (host && port && CFNumberGetValue(port, kCFNumberIntType, &number)
                && number > 0 && number <= 65535
                && CFStringGetCString(host, name, sizeof name, kCFStringEncodingASCII)
                && name[0] && !strpbrk(name, "/@?# \t\r\n")) {
                char endpoint[sizeof name + 2];
                if (strchr(name, ':') && name[0] != '[')
                    snprintf(endpoint, sizeof endpoint, "[%s]", name);
                else
                    snprintf(endpoint, sizeof endpoint, "%s", name);
                // The proxy for HTTPS destinations uses the same HTTP transport and CONNECT.
                curl_easy_setopt(handle, CURLOPT_PROXYTYPE, (long)CURLPROXY_HTTP);
                curl_easy_setopt(handle, CURLOPT_PROXYPORT, (long)number);
                curl_easy_setopt(handle, CURLOPT_PROXY, endpoint);
                curl_easy_setopt(handle, CURLOPT_NOPROXY, "");
            }
        }
    }
    CFRelease(proxies);
}

#endif
