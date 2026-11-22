FROM odoo:18.0

USER root

RUN mkdir -p /etc/odoo /mnt/extra-addons /var/lib/odoo \
    && chown -R odoo:odoo /etc/odoo /var/lib/odoo

COPY config/odoo.conf /etc/odoo/odoo.conf
COPY docker/entrypoint.sh /usr/local/bin/fsi-entrypoint.sh
RUN chmod 0755 /usr/local/bin/fsi-entrypoint.sh

USER odoo

ENTRYPOINT ["/usr/local/bin/fsi-entrypoint.sh"]
CMD []
