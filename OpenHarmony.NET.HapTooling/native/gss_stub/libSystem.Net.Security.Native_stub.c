// Stub shared library for System.Net.Security.Native on OpenHarmony (no GSS/Kerberos backend).
// Exports all 21 NetSecurityNative_* entrypoints declared in .NET 11
// src/native/libs/System.Net.Security.Native/entrypoints.c so dynamic linking of
// NativeAOT shared libraries that reference System.Net.Security succeeds without
// undefined symbol errors at dlopen time.

#include <stdint.h>

#define STUB_EXPORT __attribute__((visibility("default")))

STUB_EXPORT void     NetSecurityNative_ReleaseGssBuffer(void* buffer, uint64_t length) { (void)buffer; (void)length; }
STUB_EXPORT uint32_t NetSecurityNative_DisplayMinorStatus(void) { return 0; }
STUB_EXPORT uint32_t NetSecurityNative_DisplayMajorStatus(void) { return 0; }
STUB_EXPORT uint32_t NetSecurityNative_ImportUserName(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_ImportPrincipalName(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_ReleaseName(void) { return 0; }
STUB_EXPORT uint32_t NetSecurityNative_AcquireAcceptorCred(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_InitiateCredSpNego(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_ReleaseCred(void) { return 0; }
STUB_EXPORT uint32_t NetSecurityNative_InitSecContext(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_InitSecContextEx(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_AcceptSecContext(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_DeleteSecContext(void) { return 0; }
STUB_EXPORT uint32_t NetSecurityNative_Wrap(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_Unwrap(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_GetMic(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_VerifyMic(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_InitiateCredWithPassword(void) { return (uint32_t)-1; }
STUB_EXPORT uint32_t NetSecurityNative_IsNtlmInstalled(void) { return 0; }
STUB_EXPORT uint32_t NetSecurityNative_GetUser(void) { return (uint32_t)-1; }
STUB_EXPORT int32_t  NetSecurityNative_EnsureGssInitialized(void) { return 0; }
