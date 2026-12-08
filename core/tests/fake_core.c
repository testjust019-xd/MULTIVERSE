/* Faux cœur libretro, pour tester le moteur sans émulateur.
 *
 * Image 16x16 en RGB565 avec une ligne de 32 pixels (bourrage vert à droite) :
 * bleue au repos, rouge quand la touche A est appuyée.
 * Son : 735 images stéréo par appel (44100 Hz à 60 images/s). État sauvegardé : un compteur d'images.
 * Au chargement, le compteur démarre à la valeur du premier octet du jeu.
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct retro_game_info { const char *path; const void *data; size_t size; const char *meta; };
struct retro_system_info { const char *library_name; const char *library_version; const char *valid_extensions; bool need_fullpath; bool block_extract; };
struct retro_game_geometry { unsigned base_width, base_height, max_width, max_height; float aspect_ratio; };
struct retro_system_timing { double fps; double sample_rate; };
struct retro_system_av_info { struct retro_game_geometry geometry; struct retro_system_timing timing; };

typedef bool (*env_t)(unsigned, void *);
typedef void (*video_t)(const void *, unsigned, unsigned, size_t);
typedef void (*audio_t)(int16_t, int16_t);
typedef size_t (*audio_batch_t)(const int16_t *, size_t);
typedef void (*poll_t)(void);
typedef int16_t (*input_t)(unsigned, unsigned, unsigned, unsigned);

static env_t env_cb;
static video_t video_cb;
static audio_batch_t audio_batch_cb;
static poll_t poll_cb;
static input_t input_cb;
static uint32_t counter;

void retro_set_environment(env_t cb) { env_cb = cb; }
void retro_set_video_refresh(video_t cb) { video_cb = cb; }
void retro_set_audio_sample(audio_t cb) { (void)cb; }
void retro_set_audio_sample_batch(audio_batch_t cb) { audio_batch_cb = cb; }
void retro_set_input_poll(poll_t cb) { poll_cb = cb; }
void retro_set_input_state(input_t cb) { input_cb = cb; }

unsigned retro_api_version(void) { return 1; }

void retro_get_system_info(struct retro_system_info *info) {
    info->library_name = "fake";
    info->library_version = "0";
    info->valid_extensions = "fake";
    info->need_fullpath = false;
    info->block_extract = false;
}

void retro_get_system_av_info(struct retro_system_av_info *info) {
    info->geometry.base_width = 16;
    info->geometry.base_height = 16;
    info->geometry.max_width = 16;
    info->geometry.max_height = 16;
    info->geometry.aspect_ratio = 1.0f;
    info->timing.fps = 60.0;
    info->timing.sample_rate = 44100.0;
}

void retro_init(void) { counter = 0; }
void retro_deinit(void) {}

bool retro_load_game(const struct retro_game_info *game) {
    unsigned fmt = 2; /* RETRO_PIXEL_FORMAT_RGB565 */
    if (!game || !env_cb(10, &fmt)) return false;
    if (game->data && game->size > 0) counter = ((const uint8_t *)game->data)[0];
    return true;
}

void retro_unload_game(void) {}
void retro_reset(void) { counter = 0; }

void retro_run(void) {
    static uint16_t fb[16 * 32];
    static int16_t audio[1470];
    int i, x, y;
    poll_cb();
    counter++;
    uint16_t color = input_cb(0, 1, 0, 8) ? 0xF800 : 0x001F; /* touche A : rouge, sinon bleu */
    for (y = 0; y < 16; y++)
        for (x = 0; x < 32; x++)
            fb[y * 32 + x] = (x < 16) ? color : 0x07E0; /* bourrage vert hors de l'image */
    video_cb(fb, 16, 16, 64);
    for (i = 0; i < 1470; i++) audio[i] = (int16_t)(counter + i);
    audio_batch_cb(audio, 735);
}

size_t retro_serialize_size(void) { return sizeof(counter); }
bool retro_serialize(void *data, size_t size) {
    if (size < sizeof(counter)) return false;
    memcpy(data, &counter, sizeof(counter));
    return true;
}
bool retro_unserialize(const void *data, size_t size) {
    if (size < sizeof(counter)) return false;
    memcpy(&counter, data, sizeof(counter));
    return true;
}
