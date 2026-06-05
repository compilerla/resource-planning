# declare default build args for later stages
ARG PYTHON_VERSION=3.12 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    USER=compiler \
    USER_UID=1000 \
    USER_GID=1000

# we can start using debian 13 as soon as an ubuntu 26.04 hosted github actions runner image is available
# https://github.com/actions/runner-images
# https://launchpad.net/ubuntu/resolute/+package/gettext
# https://packages.debian.org/trixie/gettext
FROM python:3.12-bookworm

# renew top-level args in this stage
ARG PYTHON_VERSION \
    PYTHONDONTWRITEBYTECODE \
    PYTHONUNBUFFERED \
    USER \
    USER_UID \
    USER_GID

# https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry#labelling-container-images
LABEL org.opencontainers.image.source=https://github.com/compilerla/resource-planning
LABEL org.opencontainers.image.description="Docker image for the Compiler resource planning web application"
LABEL org.opencontainers.image.licenses="Apache-2.0"

# set env vars for the user, including HOME
ENV PYTHONUNBUFFERED=${PYTHONUNBUFFERED} \
    PYTHONDONTWRITEBYTECODE=${PYTHONDONTWRITEBYTECODE} \
    HOME=/home/${USER} \
    USER=${USER} \
    PATH="/${USER}/.local/bin:$PATH" \
    # update env for local pip installs
    # see https://docs.python.org/3/using/cmdline.html#envvar-PYTHONUSERBASE
    # since all `pip install` commands are in the context of $USER
    # $PYTHONUSERBASE is the location used by default
    PYTHONUSERBASE="/${USER}/.local" \
    # where to store the pip cache
    # https://pip.pypa.io/en/stable/cli/pip/#cmdoption-cache-dir
    PIP_CACHE_DIR="/${USER}/.cache/pip" \
    GUNICORN_CONF="/$USER/run/gunicorn.conf.py"

EXPOSE 8000

USER root
# install apt packages using the archives and lists cache
RUN --mount=type=cache,id=apt-archives,sharing=locked,target=/var/cache/apt/archives \
    --mount=type=cache,id=apt-lists,sharing=locked,target=/var/lib/apt/lists \
    groupadd --gid ${USER_GID} ${USER} 2>/dev/null || true && \
    useradd --uid ${USER_UID} --gid ${USER_GID} --create-home --shell /bin/bash ${USER} && \
    # pip cache dir must be created and owned by the user to work with BuildKit cache
    mkdir -p ${PIP_CACHE_DIR} && \
    # own the parent directory of PIP_CACHE_DIR
    chown -R ${USER}:${USER} /${USER}/.cache && \
    # setup $USER permissions for nginx
    mkdir -p /var/cache/nginx && \
    chown -R $USER:$USER /var/cache/nginx && \
    mkdir -p /var/lib/nginx && \
    chown -R $USER:$USER /var/lib/nginx && \
    mkdir -p /var/log/nginx && \
    chown -R $USER:$USER /var/log/nginx && \
    touch /var/log/nginx/error.log && \
    chown $USER:$USER /var/log/nginx/error.log && \
    touch /var/run/nginx.pid && \
    chown -R $USER:$USER /var/run/nginx.pid && \
    # setup directories and permissions for gunicorn, (eventual) app
    mkdir -p /$USER/app && \
    mkdir -p /$USER/run && \
    chown -R $USER:$USER /$USER && \
    # install server components
    apt-get update && \
    apt-get install -y --no-install-recommends build-essential nginx && \
    # this cleanup is still important for the final image layer size
    # remove lists from the image layer, but they remain in the BuildKit cache mount
    rm -rf /var/lib/apt/lists/*

# enter run (gunicorn) directory
WORKDIR /$USER/run

# copy gunicorn config file
COPY appcontainer/gunicorn.conf.py gunicorn.conf.py
# overwrite default nginx.conf
COPY appcontainer/nginx.conf /etc/nginx/nginx.conf
COPY appcontainer/proxy.conf proxy.conf

# enter package build dir
RUN mkdir -p /build && chown -R $USER:$USER /build
WORKDIR /build
USER $USER

# upgrade pip and install build package
# this RUN command benefits from the pipcache for downloading/installing 'build'
# the layer for this command will be cached by Docker if 'pip' and 'build' requirements don't change
RUN --mount=type=cache,id=pipcache,target=${PIP_CACHE_DIR},uid=${USER_UID},gid=${USER_GID} \
    python -m pip install --user --upgrade pip && \
    pip install --user build

# copy all source files; changes here will invalidate subsequent Docker layers
COPY . .
RUN git config --global --add safe.directory /build

# build the wheel, using pipcache for any build-time dependencies
# this layer is rebuilt if 'COPY . .' changes
RUN --mount=type=cache,id=pipcache,target=${PIP_CACHE_DIR},uid=${USER_UID},gid=${USER_GID} \
    python -m build

# enter app directory
WORKDIR /$USER/app

# copy mostly-static runtime files
COPY LICENSE LICENSE
COPY manage.py manage.py

# copy runtime files
COPY bin bin
COPY resource_planning resource_planning

# install the locally built wheel and its dependencies
# this RUN command uses pipcache; if the wheel file changes (due to code changes),
# this Docker layer will be rebuilt, but pip will use its cache for downloads
RUN --mount=type=cache,id=pipcache,target=${PIP_CACHE_DIR},uid=${USER_UID},gid=${USER_GID} \
    pip install --user $(find /build/dist -name resource_planning*.whl)

# configure container executable
ENTRYPOINT ["/bin/bash"]
CMD ["-c", "bin/setup.sh; bin/start.sh"]
