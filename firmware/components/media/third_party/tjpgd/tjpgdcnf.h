/* TJpgDec System Configurations R0.03; pop!calc fixed portable configuration.
 * Derived from Espressif esp_jpeg/tjpgd/tjpgdcnf.h; see provenance.json.
 */
#define JD_SZBUF 1024
#define JD_FORMAT 1
#define JD_USE_SCALE 1
#define JD_TBLCLIP 0
#define JD_FASTDECODE 1
#define JD_DEFAULT_HUFFMAN 0
/* Avoid accidental linkage to a target's incompatible ROM decoder. */
#define jd_prepare popcalc_tjpgd_prepare
#define jd_decomp popcalc_tjpgd_decomp
