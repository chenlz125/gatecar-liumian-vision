/* GateCar SDK V2 <-> Liumian port. GPL-3.0.
 * This file supplies the environment; code/ remains the editable algorithm.
 */
#include "gatecar_api_v2.h"
#include "gatecar_draw.h"
#include "code/camera.h"
#include "lm_settings.h"
#include "lm_lighting.h"
#include <math.h>
#include <string.h>

_Static_assert(LM_IMAGE_W == GATECAR_CAMERA_WIDTH, "Liumian camera width must match SDK");
_Static_assert(LM_IMAGE_H == GATECAR_CAMERA_HEIGHT, "Liumian camera height must match SDK");

uint8 mt9v03x_image[LM_IMAGE_H][LM_IMAGE_W];
static uint8 output_image[LM_IMAGE_H][LM_IMAGE_W];
static double last_frame_s, error;
static int have_frame, line_found;
static GateCarVisionDebug debug;

void LM_OutImageSet(int x, int y, uint8 value) {
    if (x >= 0 && x < LM_IMAGE_W && y >= 0 && y < LM_IMAGE_H) output_image[y][x] = value;
}
uint8 LM_OutImageGet(int x, int y) {
    return x >= 0 && x < LM_IMAGE_W && y >= 0 && y < LM_IMAGE_H ? output_image[y][x] : 0;
}
void LM_DrawPoint(int x, int y, unsigned int color) {
    gatecar_draw_point(x, y, color & 255, (color >> 8) & 255, (color >> 16) & 255);
}
void LM_DrawLine(int x0, int y0, int x1, int y1, unsigned int color) {
    gatecar_draw_line(x0, y0, x1, y1, color & 255, (color >> 8) & 255, (color >> 16) & 255);
}
void LM_DrawRect(int x0, int y0, int x1, int y1, unsigned int color) {
    LM_DrawLine(x0,y0,x1,y0,color); LM_DrawLine(x1,y0,x1,y1,color);
    LM_DrawLine(x1,y1,x0,y1,color); LM_DrawLine(x0,y1,x0,y0,color);
}
/* The upstream sample logs in image_process(). Keep compatibility without
 * making printf part of the simulation's 5ms control loop. */
void LM_Log(LM_log_level_enum level, const char *fmt, ...) {(void)level; (void)fmt;}
void LM_LogAt(int x, int y, LM_log_level_enum level, const char *fmt, ...) {
    (void)x; (void)y; (void)level; (void)fmt;
}
void LM_LogClear(void) {}
int LM_GetImageWidth(void) {return LM_IMAGE_W;}
int LM_GetImageHeight(void) {return LM_IMAGE_H;}
int LM_GetOutputWidth(void) {return LM_IMAGE_W;}
int LM_GetOutputHeight(void) {return LM_IMAGE_H;}

static double clamp(double v, double limit) {return fmax(-limit, fmin(limit, v));}

void gatecar_reset(void) {
    memset(mt9v03x_image, 0, sizeof(mt9v03x_image));
    memset(output_image, 0, sizeof(output_image));
    memset(&debug, 255, sizeof(debug));
    have_frame = line_found = 0; last_frame_s = error = 0;
    LM_LightingInit();
    image_init();
}

void gatecar_step(const GateCarInputV2 *in, GateCarOutputV2 *out) {
    /* Never process a held frame twice. Stop if the last capture is stale. */
    if (in->frame_new) {
        int count = 0, aim_y_sum = 0;
        double sum = 0;
        unsigned int lo = 255, hi = 0;
        have_frame = 1; last_frame_s = in->frame_time_s;
        memcpy(mt9v03x_image, in->camera_gray, sizeof(mt9v03x_image));
        LM_LightingApply(&mt9v03x_image[0][0]);
        memset(&debug, 255, sizeof(debug));
        line_found = 0;
        if (image_process()) {
            for (int y = LM_IMAGE_H-1; y >= 0; --y) {
                int left = left_line[y], right = right_line[y];
                int good = left > 0 && right < LM_IMAGE_W-1 && right-left >= 3 && right-left < LM_IMAGE_W-4;
                if (good) {
                    debug.left_x[y] = (int16_t)left;
                    debug.right_x[y] = (int16_t)right;
                    debug.center_x[y] = (int16_t)mid_line[y];
                    /* The road can fill the entire near field. Use up to 12
                     * nearest visible pairs instead of assuming a fixed row. */
                    if (y >= LM_IMAGE_H/6 && count < 12) {
                        sum += mid_line[y]; aim_y_sum += y; ++count;
                    }
                }
            }
            for (int p = 0; p < GATECAR_CAMERA_PIXELS; ++p) {
                unsigned int v = in->camera_gray[p];
                if (v < lo) lo = v;
                if (v > hi) hi = v;
            }
            line_found = count >= 3 && hi-lo >= 8;
            if (line_found) {
                double center = sum/count;
                error = ((LM_IMAGE_W-1)/2.0-center)/((LM_IMAGE_W-1)/2.0);
                debug.aim_x = (int16_t)center; debug.aim_y = (int16_t)(aim_y_sum/count);
            }
        }
        gatecar_draw_begin(GATECAR_PARAM_PREVIEW_BINARY ? &output_image[0][0] : &mt9v03x_image[0][0]);
        for (int y = 0; y < LM_IMAGE_H; ++y) {
            if (debug.center_x[y] < 0) continue;
            LM_DrawPoint(debug.left_x[y], y, LM_COLOR_GREEN);
            LM_DrawPoint(debug.right_x[y], y, LM_COLOR_BLUE);
            LM_DrawPoint(debug.center_x[y], y, LM_COLOR_RED);
        }
        gatecar_draw_present();
    }
    out->vision = debug;
    out->enabled = have_frame && line_found && !in->kill &&
        in->time_s >= last_frame_s && in->time_s-last_frame_s <= .20;
    out->speed_m_s = out->enabled ? fmin(LM_SPEED_M_S, fmax(0, in->motor_max_speed_m_s)) : 0;
    double turn = out->enabled ? clamp(error*LM_GAIN, 1) : 0;
    out->steer_deg = turn*25;
    out->yaw_rate_deg_s = turn*100;
    /* Keep differential wheel speeds within the same motor speed contract. */
    if (in->differential && in->track_width_m > 0) {
        double limit = fmax(0, in->motor_max_speed_m_s-out->speed_m_s)*2/in->track_width_m*180/3.141592653589793;
        out->yaw_rate_deg_s = clamp(out->yaw_rate_deg_s, fmin(720, limit));
    }
}
