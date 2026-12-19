/* Linux porter: clang24 emits N_UNDF|N_EXT (not N_WEAK_REF) for weak_import
 * hooks. Apple ld64 binds missing weak imports to zero; these weak definitions
 * reproduce that. Also provides boot-progress hooks (libBootProgress.a is not
 * force-loaded to avoid duplicate defs with the display archive). */
#define F0(n) __attribute__((weak)) int n(void) { return 0; }
#define FU(n) __attribute__((weak)) unsigned int n(void) { return 0; }
#define F64I(n) __attribute__((weak)) unsigned long long n(int x) { (void)x; return 0; }
#define FVP(n) __attribute__((weak)) void n(void) {}
#define DV(n,t) __attribute__((weak)) t n = 0
F64I(sheng_cpu_idle_mach); F0(sheng_edge_prime_cpu); FU(sheng_sched_cpu_running_role);
F0(sheng_sched_has_active_gpu_render); FU(sheng_gpu_busy_pm); FU(sheng_gpu_note_display_wait);
FU(sheng_sched_low_power); F0(sheng_sched_note_gpu_client_thread);
FVP(sheng_unnest_hook); FVP(sheng_user_exit_hook); FVP(sheng_user_fault_hook);
DV(native_aks_call_detail,void *); DV(native_aks_per_user_not_found,void *);
DV(native_aks_soft_screen_lock,void *); DV(native_devauth_stats,void *);
F0(native_goodix_touch_probe); DV(native_legacy_swap_pending,void *); DV(native_pmap_user_mappings,void *);
F0(native_ufs_query_desc); F0(native_ufs_rpmb_scsi);
__attribute__((weak)) int native_ufs_store_readv(const void *r, unsigned int c) {(void)r;(void)c;return 0;}
__attribute__((weak)) int native_ufs_store_write_cached(unsigned long long a,unsigned int b,const void *c){(void)a;(void)b;(void)c;return 0;}
FVP(arm64_platform_idle_enter_hook); FVP(arm64_platform_idle_resume_hook); FVP(arm64_platform_sleep_hook);
DV(armcpu_irq_ring,void *); DV(armcpu_irq_ring_at,void *);
FVP(boot_reset_watchdog_ping); FVP(boot_reset_watchdog_sleep_resume); FVP(boot_reset_watchdog_sleep_suspend);
FVP(boot_log_checkpoint); FVP(boot_log_panic_record); FVP(boot_log_process_exit);
FVP(boot_log_startup_result); FVP(boot_cache_input_capture);
__attribute__((weak)) unsigned long long __udivti3(unsigned long long a,unsigned long long b){(void)b;return a?a:1;}
__attribute__((weak)) unsigned long long __llvm_profile_get_size_for_buffer_internal(void){return 0;}
__attribute__((weak)) int __llvm_profile_write_buffer_internal(char *b){(void)b;return 0;}
/* boot-progress hooks (libBootProgress.a not linked) */
DV(boot_progress_active,int); FVP(boot_progress_bind); FVP(boot_progress_critical_exit);
FVP(boot_progress_exit); FVP(boot_progress_init); FVP(boot_progress_irq);
FVP(boot_progress_process_stage); FVP(boot_progress_putc); FVP(boot_progress_start);
FVP(boot_progress_user_abort); FVP(boot_progress_user_breakpoint);
DV(sheng_fw_adsp_blob,const void *); DV(sheng_fw_adsp_blob_size,unsigned long long);
DV(sheng_fw_adsp_dtb_blob,const void *); DV(sheng_fw_adsp_dtb_blob_size,unsigned long long);
/* bootstrap-link hook: verified block manifest (provider archive built later) */
__attribute__((weak)) int native_verified_block_manifest_sha384(unsigned int dev, const char *uuid, unsigned char *digest){(void)dev;(void)uuid;(void)digest;return 0;}

/* bootstrap-link stubs for boot-progress / display / storage / crypto hooks */
FVP(boot_log_rounds); FVP(boot_log_startup_stage);
F0(corecrypto_kext_start);
F0(native_legacy_display_late_probe); F0(native_legacy_display_probe);
F0(native_ram_block_gpu_addon); F0(native_ram_block_volume_seed);
F0(native_source_storage_start);
F0(native_verified_block_root_authorized); F0(native_verified_block_volume_device);
FVP(sheng_boot_watchdog_policy);
