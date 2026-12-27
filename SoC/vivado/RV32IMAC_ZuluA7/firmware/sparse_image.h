#ifndef ZULU_SPARSE_IMAGE_H
#define ZULU_SPARSE_IMAGE_H

typedef unsigned char sparse_u8;
typedef unsigned int sparse_u32;

typedef int (*sparse_sector_reader)(void *context);
typedef void (*sparse_progress_callback)(sparse_u32 loaded, sparse_u32 total);

int sparse_image_load(void *context, sparse_sector_reader read_sector,
                      volatile sparse_u8 *sector, sparse_u32 packed_size,
                      volatile sparse_u8 *destination, sparse_u32 max_size,
                      sparse_progress_callback progress);

#endif
