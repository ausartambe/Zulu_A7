#include "sparse_image.h"

#define SECTOR_SIZE 512u

static const sparse_u32 crc_table[16] = {
    0x00000000u, 0x1db71064u, 0x3b6e20c8u, 0x26d930acu,
    0x76dc4190u, 0x6b6b51f4u, 0x4db26158u, 0x5005713cu,
    0xedb88320u, 0xf00f9344u, 0xd6d6a3e8u, 0xcb61b38cu,
    0x9b64c2b0u, 0x86d3d2d4u, 0xa00ae278u, 0xbdbdf21cu
};

static sparse_u32 read_le32(const volatile sparse_u8 *p) {
    return (sparse_u32)p[0] | ((sparse_u32)p[1] << 8) |
           ((sparse_u32)p[2] << 16) | ((sparse_u32)p[3] << 24);
}

static sparse_u32 update_crc(sparse_u32 crc, const volatile sparse_u8 *bytes,
                             sparse_u32 size) {
    for (sparse_u32 i = 0; i < size; ++i) {
        crc ^= bytes[i];
        crc = (crc >> 4) ^ crc_table[crc & 15u];
        crc = (crc >> 4) ^ crc_table[crc & 15u];
    }
    return crc;
}

int sparse_image_load(void *context, sparse_sector_reader read_sector,
                      volatile sparse_u8 *sector, sparse_u32 packed_size,
                      volatile sparse_u8 *destination, sparse_u32 max_size,
                      sparse_progress_callback progress) {
    static const char magic[8] = {'Z', 'S', 'P', 'A', 'R', 'S', 'E', '1'};
    sparse_u32 total, records, expected_crc, consumed = SECTOR_SIZE, written = 0;
    sparse_u32 crc = 0xffffffffu;

    if (packed_size < SECTOR_SIZE || (packed_size & (SECTOR_SIZE - 1)) ||
        !read_sector(context)) return 0;
    for (sparse_u32 i = 0; i < 8; ++i)
        if (sector[i] != (sparse_u8)magic[i]) return 0;
    if ((update_crc(0xffffffffu, sector, SECTOR_SIZE - 4) ^ 0xffffffffu) !=
        read_le32(sector + SECTOR_SIZE - 4)) return 0;
    total = read_le32(sector + 8);
    if (!total || total > max_size || read_le32(sector + 12) != packed_size)
        return 0;
    records = read_le32(sector + 16);
    expected_crc = read_le32(sector + 20);
    if (!records || records > (packed_size / SECTOR_SIZE) - 1) return 0;
    if (progress) progress(0, total);

    for (sparse_u32 record = 0; record < records; ++record) {
        sparse_u32 kind, length;
        if (consumed == packed_size || !read_sector(context)) return 0;
        consumed += SECTOR_SIZE;
        crc = update_crc(crc, sector, SECTOR_SIZE);
        kind = read_le32(sector);
        length = read_le32(sector + 4);
        if (kind > 1 || !length || length > total - written ||
            (written & 3u) || ((length & 3u) && written + length != total))
            return 0;
        if (kind == 0) {
            if (length & 3u) return 0;
            volatile sparse_u32 *out = (volatile sparse_u32 *)(destination + written);
            for (sparse_u32 i = 0; i < length / 4; ++i) out[i] = 0;
            written += length;
            if (progress) progress(written, total);
        } else {
            while (length) {
                sparse_u32 count = length < SECTOR_SIZE ? length : SECTOR_SIZE;
                if (consumed == packed_size || !read_sector(context)) return 0;
                consumed += SECTOR_SIZE;
                crc = update_crc(crc, sector, SECTOR_SIZE);
                volatile sparse_u32 *out = (volatile sparse_u32 *)(destination + written);
                const volatile sparse_u32 *in = (const volatile sparse_u32 *)sector;
                sparse_u32 i = 0;
                for (; i + 4 <= count; i += 4) out[i / 4] = in[i / 4];
                for (; i < count; ++i) destination[written + i] = sector[i];
                written += count;
                length -= count;
                if (progress) progress(written, total);
            }
        }
    }
    return written == total && consumed == packed_size &&
           (crc ^ 0xffffffffu) == expected_crc;
}
