---
name: abeta-aidlc-push-fullstack
description: "Wire end-to-end Multi-Platform Push Notifications and a Durable Real-Time SSE Notification Inbox across go-app-kit@v0.29.0 (Web Push RFC 8291/8292 VAPID w/ NIST P-256 validation, SanitizePushAssetURL SVG/asset hardening, FCM HTTP v1 w/ webpush.notification, data.priority defaults & JWT/request error propagation, Direct APNs HTTP/2 .p8, recipient-TZ quiet hours, notifications/pgstore & mongo.PushDeviceStore), sdui-bff@v0.8.0 (PostgreSQL pgx + fieldcrypto + consent + outbox + SSE), @abeta.dev/push@0.43.0 (React 19 + FCM SW webpush.notification/fcm_options.link envelope parity + SVG/action/clickPath hardening + subpath /admin/sw.js auto-scope, excludeScopePaths, scope-partitioned IDB & tab isolation + Service Worker window-client relay + apiBaseUrl + preLogoutUnsubscribe + channelScope + Authenticated SSE w/ onReconnect reconciliation, Leader Election & isolated fallback bus), and kmp :push@0.14.0 (Android/iOS/Desktop/Wasm + 3 WCAG AA Compose atoms)."
---

# Abeta-dev Full-Stack Push Notifications & SSE Inbox Blueprint

Use this cross-repo integration guide to deploy zero-lock-in, cross-platform Push Notifications + Durable Notification Inbox across Web PWA, Android, iOS, watchOS, and Desktop.

## 1. Four-Layer Architecture & Exact Coordinates

| Layer | Package / Module | Version | Key APIs |
| :--- | :--- | :---: | :--- |
| **Core Push Engine (Go)** | `github.com/abeta-dev/go-app-kit/notifications`, `notifications/pgstore` & `mongo` | `v0.29.0` | `GenerateVAPIDKeys`, `NewWebPushSender` (RFC 8291/8292 + `urlguard`), `ValidateWebPushSubscription` (NIST P-256), `SanitizePushAssetURL`, `NewFCMSender` (`webpush.notification` + `data.priority` defaults), `NewAPNSSender` (ES256 `.p8` 45m rotation), `NewPushDispatcher` (`WithPushAPNS`, `WithPushQuietHours`, `WithPushRecipientTimezone`, `DispatchWithOptions`), `pgstore.NewStore`, `mongo.NewPushDeviceStore`, `EvaluateCascadeWithPush` |
| **Runtime API, DB & SSE (Go)** | `github.com/abeta-dev/sdui-bff` | `v0.8.0` | `pushstore.PGStore` (`go-libs/fieldcrypto` AAD AES-256-GCM + `BlindIndex`, `consent.NewReceipt`, `outbox.Relay`), 11 REST/SSE routes (`/api/v1/push/*`, `/api/v1/notifications/*`, `/api/v1/notifications/stream`) |
| **Web / PWA SDK (React 19)** | `@abeta.dev/push` (`.`, `./fcm`, `./sw`, `./react`) | `0.43.0` | `PushClient` (`preLogoutUnsubscribe`), `bindAuthLogout`, `VapidPushAdapter` (auto subpath scope), `MockPushAdapter`, `FcmPushAdapter`, `attachWebPushHandlers` (FCM `webpush.notification`/`fcm_options.link` parity, SVG/action/clickPath hardening, `excludeScopePaths`, scope-partitioned IDB, subpath tab isolation & window-client relay, `apiBaseUrl`), `startAuthenticatedSseStream` (`onReconnect`), `startLeaderElectedSseStream` (`channelScope` + isolated fallback bus), `createTabLeaderElection`, `PushProvider`, `PushPermissionBanner`, `NotificationPreferencesCard`, `NotificationBellInbox`, `templates/{sw,firebase-messaging-sw}.js` |
| **Native Multiplatform (KMP)** | `io.github.abeta-dev:push` + `:ui-atoms` | `0.14.0` | `PushCoordinator`, `HttpPushGateway`, `AndroidPushChannelHelper`, `ApplePushTokenFormatter`, `DesktopNotificationStreamBridge`, `UiPushPermissionBanner`, `UiNotificationPreferencesCard`, `UiNotificationInboxRow` |

## 2. Mandatory Security & Platform Invariants
- **iOS Safari 16.4+ PWA**: Push only works in installed standalone mode (`isIOS && !isStandalone` → show "Add to Home Screen" guidance, never a broken Enable button).
- **Shared-Device Logout Teardown**: Auth logout MUST revoke local subscription/token and call `DELETE /api/v1/push/devices/{deviceId}`; backend enforces `UNIQUE(tenant_id, device_id)`.
- **Anti-SSRF & Open-Redirect**: Validate every Web Push endpoint with `go-libs/urlguard` + relay allowlist and validate every `clickPath` starts with `/` (no `//`, `\`, or `javascript:`).
- **Lock-Screen Privacy & 4 KiB Cap**: Never put OTPs, PAN/GSTIN, or financial amounts in push payloads; enforce `<= 4,096` bytes and fetch sensitive details after authenticated open.
